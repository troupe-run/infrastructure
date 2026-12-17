# Proposal

Issue: #350.

## Why

`scripts/guard.py` is 257,182 bytes, more than five times the size gate's 49,152 (#271, change `gate-files`). It
passes only through its own `[size.allow]` ceiling in `quality-gates.toml`, which #592 raised to 258,048 as the last
raise before this split (owner, 2026-12-16). A review can't read it in one or two Reads, and #591 and #593, which
change `commit_checks`, wait to land in the split files.

## What Changes

- **Three functions already over the complexity limit are refactored under it before they move** (design D6),
  in the same commit: `gh_decision` (46), `_PowerShellReader.split` (37) and `skip_hooks` (26). The
  complexity gate compares a function with the same file at the base, so moved into a new module each would count
  as new and fail it. Each keeps its logic; branches move into named helpers (owner, 2026-12-17).
- **guard.py is split into ten modules plus itself, each under 49,152 bytes** (design D1). Every top-level statement
  moves verbatim, with its comments, to the module for its concern; guard.py keeps the entry points the hooks and
  workflows call (`python scripts/guard.py <entry>`), and re-exports every name other scripts and the tests read as
  `guard.X`. No rule, decision or message changes, except item 4.
- **The guard's grant check covers every module** (design D3). Today a guard edited on a branch grants nothing
  because `guard_is_reviewed` compares guard.py with `origin/main`. After the split, an edited module would still
  grant unless it is compared too, so it compares guard.py and each module.
- **The other places that name guard.py name the modules too** (design D4): `OPENSPEC_ALL_PATHS` (a change to the
  guard validates every spec), `guard_tests_needed.py`'s `DEPENDS_ON`, and the delivered files in
  `tofu/guard_delivery.tf`. One list, `GUARD_MODULES`, holds the module paths, and a test checks it against all
  three and against what guard.py imports.
- **Two refusal fixes that say a list lives in `scripts/guard.py`** (the gh allow-list's "not listed" fix, and
  commit-checks' timeout message) name the module the list now lives in.
- **The `[size.allow]` entry for `scripts/guard.py` is removed**, in the same change as the split, since the gate
  fails an entry for a file that fits.
- **The modules are delivered** to troupe, website and claude-plugins with guard.py (design D5): 30 files created
  and 6 changed in the plan (the list there names the files).

Out of scope:
- The git hooks' comment "The rules live in scripts/guard.py": guard.py is still the entry point, and changing it
  would deliver three hooks for a comment.
- `tofu/probe/main.tf`, which delivers guard.py to a throwaway repository to test the delivery, and never runs it.
- Changing any rule. #591 and #593 start after this merges.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `development-workflow`: "The guard grants the gh commands it allows" says only a guard whose every file matches
  `origin/main` grants, and its edited-guard scenario covers a module.
- `development-workflow`: "A pull request is validated for what it touches" counts a change to any of the guard's
  modules as a change to the guard, so it validates every spec, and its version-moving scenario names a module.
- `pull-requests`: "The guard grants an agent's lease push of its own pull request's branch", the same.
- `guard-delivery`: an ADDED requirement that the guard's modules are delivered with it, so a fresh clone of each
  target runs every hook.

## Impact

- `scripts/guard.py` and ten new `scripts/guard_*.py` modules; `scripts/guard_tests_needed.py`;
  `quality-gates.toml`; `tofu/guard_delivery.tf`; docs that point at a list's place in guard.py.
- Tests: `scripts/tests/conftest.py` copies every module into its throwaway repository, and the ten
  `monkeypatch.setattr(guard, ...)` calls whose name another module reads patch that module (design D2). New tests
  cover an edited or missing module, and check `GUARD_MODULES`.
- **Delivered files, in every target in `guard_targets`: troupe, website and claude-plugins.** Each gets ten new
  `scripts/guard_*.py` files, a changed `scripts/guard.py`, a changed `.github/guard-delivery.json`, and a changed
  `.github/workflows/claude-review.yml` (a comment naming where `REVIEW_LABEL` and `REVIEW_BOT` now live). The plan:
  30 to add, 9 to change, 0 to destroy. The owner approves it, and the owner accepted the seconds-long window in
  which a target's new guard.py can arrive before its modules (2026-12-17; design D5).
- #350 is closed by this change's pull request.
