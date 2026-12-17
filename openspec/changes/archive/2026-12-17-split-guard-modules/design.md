# Design

## Context

See proposal.md, "Why". `scripts/guard.py` is one standard-library module, run as a file by every hook
(`uv run --no-project python scripts/guard.py <entry>`), by `guard.yml` (`ci`) and by `ci.yml` (`check-scope`).
`check.py`, `oob.py`, `auto_merge.py` and `guard_pytest.py` import it, and 46 test files read about 150 of its names
as `guard.X`. mypy runs `--strict`, so a name another file reads through `guard` must be re-exported explicitly.
Run as a file, guard.py is `__main__`; a module that imported `guard` would load a second copy.

The delivery (`tofu/guard_delivery.tf`) is one `github_repository_file.guard` resource over `guard_files`, and
`hook_modes.py` and `delivery_preview.py` key on that resource.

## Goals / Non-Goals

**Goals:**
- Every file under 49,152 bytes, with room for #591 and #593 in the module they change.
- The same decision, with the same text, for every input, apart from the two fixes that name where a list lives.
- A review can check that the split moved code and changed nothing else, and, in a commit of its own before it,
  that D6's refactor kept every decision.

**Non-Goals:**
- Renaming, reordering or refactoring anything inside a moved statement, beyond D6's three functions.
- Changing how the hooks or workflows call the guard.

## Decisions

### D1. Ten modules by concern, an acyclic import graph, guard.py as the entry

| Module | About | Concern | Imports |
|---|---|---|---|
| `guard.py` | 35 KB | Entry points, `main`, `guard_is_reviewed`, re-exports | all |
| `guard_facts.py` | 8 KB | Rule ids, `Decision`, shared constants, git facts | none |
| `guard_commits.py` | 33 KB | Git-level rules, check paths and scopes, `commit_checks` | facts |
| `guard_shell.py` | 40 KB | Reading shell and PowerShell commands, `skip_hooks` | facts |
| `guard_gh_words.py` | 15 KB | Reading a gh command: repository, flags, API, GraphQL, throwaway repositories | facts |
| `guard_pr.py` | 12 KB | `pr_closes_issue`, review tiers, the review-thread rule | facts, shell, gh_words |
| `guard_gh.py` | 26 KB | The gh allow-lists, owner-only rules, `gh_decision`, `guard_tamper` | facts, shell, gh_words, pr |
| `guard_push.py` | 18 KB | Force-push rules | facts, shell, gh_words, pr |
| `guard_claude.py` | 15 KB | `shell_decisions`, grants, `edit_decision`, overrides | facts, commits, shell, gh, pr, push |
| `guard_range.py` | 34 KB | A range of commits (pre-push, CI), the Dependabot exemption | facts, commits |
| `guard_github.py` | 36 KB | GitHub-only checks: skill links, skillsScope, strict OpenSpec, capability label, blocked-by | facts, range |

The sections already in guard.py (its `# ---` banners) give most boundaries. Where a section's names would make a
cycle, the name moves to the module that both sides import: `committing_paths` to facts, `_plain_shell_text` to
shell, `grantable_push` and `shell_decisions` to claude. A header constant that one module alone reads moves to
that module. No module imports `guard`.

The move is mechanical: a generator takes each top-level statement (with the comments and blank lines above it, and
an attribute docstring after it) into its module, and writes each module's imports from the names it reads. Each
module opens with the source note and a docstring saying what it holds. A check run as task evidence shows every
line of the old guard.py appears in the new files as often as before, apart from the import lines, guard.py's
re-export block and the moved text in items D3 and D4.

Imported modules have their bytecode cached in a `__pycache__` beside them, which the single guard.py, run as
`__main__`, never had. So guard.py sets `sys.dont_write_bytecode` before it imports a module: running the hook
writes nothing into the repository that runs it, as before, and compiles the same source each run, as before. The
targets ignore `__pycache__/` today, but a repository that didn't would see the files as untracked, and the hooks'
own tests commit with `git add -A`.

Alternatives: a `guard/` package would change every hook's command line and the delivery of a directory; fewer,
larger modules (five of about 50 KB) would sit at the gate from the start.

### D2. guard.py re-exports what other files read; tests patch the module that reads a name

guard.py imports, with `name as name`, every public top-level name of every module, so every name another script
or a test reads as `guard.X`, in this repository and in every target, keeps working and mypy accepts it. A test
(`test_every_public_name_of_a_module_is_readable_as_guard_x`) holds guard.py to that, so a name added to a module
later can't be missed: re-exporting only the names in use today would need each target's files to check against. The targets read four that this repository
doesn't: their `scripts/openspec_pinned.py` reads `OPENSPEC_PIN`, `OPENSPEC_TIMEOUT_SECONDS` and
`OpenSpecUnavailableError`, and troupe's release-workflow test reads `reserved_release_branch`. A test that patches a name with `monkeypatch.setattr(guard, ...)` patches only
guard.py's binding: the module whose function reads it keeps its own. So the ten such calls patch that module
(`guard_push.read_push_target`, `_PUSH_TARGETS` and `REVIEW_LOOKUP_TIMEOUT_SECONDS`, `guard_pr.read_review_thread` and
its `REVIEW_LOOKUP_TIMEOUT_SECONDS`, `guard_github.OPENSPEC_TIMEOUT_SECONDS`, `guard_claude.gh_help_request`).
`github_get` and `guard_is_reviewed` are read through guard.py's own binding, by the entry points that stay there, so
their patches don't change. `conftest.py`'s throwaway repository copies every module, since
guard.py alone no longer runs.

Alternative: each module reads such names through `guard` at call time. Rejected: it's a second copy of guard.py
when run as a file, and an indirection kept only for tests.

### D3. The grant check compares every module

`guard_is_reviewed(root, running)` hashes `running` (guard.py) and each module in `GUARD_MODULES` beside it, and
grants only when every hash equals `origin/main`'s blob for that path. Any doubt (a module missing on disk or on
`origin/main`, git failing) is no grant, as today. Without this, editing `guard_gh.py`'s `GH_GRANTED` on a branch
would grant (specs: development-workflow, pull-requests).

### D4. One list of the modules

`GUARD_MODULES` in `guard_facts.py` names the ten module paths. `OPENSPEC_ALL_PATHS` is guard.py, guard.yml and
`GUARD_MODULES`, so a change to a module validates every spec, as a change to guard.py does. A test reads the
modules guard.py imports (its AST), and checks that set equals `GUARD_MODULES`, that each is in `guard_files` in
`tofu/guard_delivery.tf`, and that `guard_tests_needed.py`'s `DEPENDS_ON` covers each (spec: guard-delivery).
`DEPENDS_ON` names them, as it names guard.py.

### D5. One delivery resource, as quality_audit.py's split did

The modules join `guard_files`. The apply creates them and updates guard.py in one run, so for seconds a target's
main can hold the new guard.py before every module, and an apply that fails part way leaves a target's hooks
failing to import until the next apply. #271 shipped quality_audit.py the same way. Delivering the modules first
would need a second resource with `depends_on`, and changes to `hook_modes.py` and `delivery_preview.py`. The owner
accepted the window (2026-12-17).

The modules are protected from auto-merge like guard.py: `auto-merge.toml`'s defaults name `scripts/guard_*.py`, so
the config alone protects them in every repository, not only where `scripts/**` or a delivered list happens to.

The delivery probe (`tofu/probe/main.tf`, "the same shape as the live delivery") delivers the modules with guard.py
too, from its own `probe_guard_files` list, so a probe run gets a guard that can import them. It is off by default
(`probe_delivery = false`), so the plan doesn't change.

### D6. Three functions refactored under the complexity limit before the move

The complexity gate (spec: quality-gates) fails a function above 25 that is new or more complex than at the base,
and it finds the base by path. Moved into a new module, `gh_decision` (46), `_PowerShellReader.split` (37) and
`skip_hooks` (26) would each be new there. The owner chose to bring them under the limit in this change
(2026-12-17). It lands in the same commit as the split: in a commit of its own, guard.py would still be one file,
and the refactor's helpers take it past its `[size.allow]` ceiling, which the owner's rule is to split rather than
raise. The two steps stay apart in the evidence instead: the refactored guard.py alone, before the move, decides
the corpus byte-identically to main (task 1.3), and the split differs from main only by 2.4's naming (task 4.1). The refactor:

- `gh_decision` keeps the global flags, `help` and `search`, and hands `gh api` to `_gh_api_decision` and every
  other command to `_gh_command_decision`, each the old branch's body unchanged (9, 15 and 24).
- `_PowerShellReader.split` gets `_comment_end` (`#` and `<#` comments), `_single_quoted_end` and `_double_quoted`
  (24, from 37). `_double_quoted` returns the commands in its `$(...)`, which `split` adds to the statement's;
  nothing else reads them before, and an error leaves the statement unused either way.
- `skip_hooks` gets `_commit_short_no_verify` (`-n` in git commit's short flags) and `_config_moves_hooks_path`
  (11, from 26).

Each helper is reached only from the branch it came from, so no input reaches a branch it didn't reach before. The
differential run (tasks 1.1, 1.3) over main and the refactored guard.py is byte-identical.

Alternatives: teach the gate that a moved function keeps its base (a change to the delivered quality_gates.py and
its spec), or exclude the guard from the gate. The owner chose the refactor.

## Risks / Trade-offs

- [A moved statement changes meaning in its new module, such as a name bound to a different object] → the full test
  suite, unchanged apart from D2, plus a differential run: every command string, path and message in the tests,
  through main's guard and the split one, gives byte-identical decisions (task evidence).
- [A test reads `guard.X` for a name not re-exported] → mypy `--strict` and the test run fail on it.
- [A target's fresh clone can't import a module] → task evidence clones each target's main, adds the delivered
  files, and runs every entry point.

## Migration Plan

1. This change merges; the owner approves its plan: in troupe, website and claude-plugins, 10 files created
   (`scripts/guard_*.py`) and 3 changed (`scripts/guard.py`, `.github/guard-delivery.json`,
   `.github/workflows/claude-review.yml`), 30 to add and 9 to change in all.
2. Rollback: revert the merge commit; the next plan deletes the modules and restores guard.py.
