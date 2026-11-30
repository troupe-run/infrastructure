# Tasks

## 1. The limit

- [x] 1.1 Add a test to `scripts/tests/test_guard_docs.py` (tagged `docs`, as the guard's tag check requires) that `docs/development-workflow.md` states the check's limit as `CHECK_TIMEOUT_SECONDS / 60` minutes; see it pass at 600 s / 10 minutes, then fail once the constant is 900
- [x] 1.2 Set `CHECK_TIMEOUT_SECONDS = 900.0` in `scripts/guard.py`; every test in `scripts/tests/test_guard_commit_rules.py` passes, and the new one fails while the doc says 10 minutes
- [x] 1.3 In `docs/development-workflow.md` "What a commit runs", say 15 minutes and add the agent note (Claude Code stops a foreground command at 600 s, so run a commit whose check can take longer with `run_in_background`); the new test passes
- [x] 1.4 `grep` finds no other statement of the old limit (10 minutes / 600 s) in `scripts/`, `docs/`, `openspec/specs/` or `CLAUDE.md`, apart from unrelated 600s; `uv run scripts/check.py` passes

## Workflow follow-up

- Open the draft pull request with `Closes #445`. Archive before marking it ready.
- After the merge, the owner approves the `tofu` apply on main that delivers `scripts/guard.py`; confirm troupe's and website's `scripts/guard.py` on main say 900.
