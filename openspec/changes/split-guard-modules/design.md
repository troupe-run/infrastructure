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
- A review can check that the split moved code and changed nothing else.

**Non-Goals:**
- Renaming, reordering or refactoring anything inside a moved statement.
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

Alternatives: a `guard/` package would change every hook's command line and the delivery of a directory; fewer,
larger modules (five of about 50 KB) would sit at the gate from the start.

### D2. guard.py re-exports what other files read; tests patch the module that reads a name

guard.py imports, with `name as name`, every name another script or a test reads as `guard.X`, so those keep
working and mypy accepts them. A test that patches a name with `monkeypatch.setattr(guard, ...)` patches only
guard.py's binding: the module whose function reads it keeps its own. So the eight such calls patch that module
(`guard_github.github_get`, `guard_push.read_push_target`, and so on), and `guard_is_reviewed`, which stays in
guard.py with its caller, is patched as before. `conftest.py`'s throwaway repository copies every module, since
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

## Risks / Trade-offs

- [A moved statement changes meaning in its new module, such as a name bound to a different object] → the full test
  suite, unchanged apart from D2, plus a differential run: every command string, path and message in the tests,
  through main's guard and the split one, gives byte-identical decisions (task evidence).
- [A test reads `guard.X` for a name not re-exported] → mypy `--strict` and the test run fail on it.
- [A target's fresh clone can't import a module] → task evidence clones each target's main, adds the delivered
  files, and runs every entry point.

## Migration Plan

1. This change merges; the owner approves its plan: in troupe, website and claude-plugins, 10 files created
   (`scripts/guard_*.py`) and 2 changed (`scripts/guard.py`, `.github/guard-delivery.json`), 30 to add and 6 to
   change in all.
2. Rollback: revert the merge commit; the next plan deletes the modules and restores guard.py.
