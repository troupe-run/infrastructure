# Tasks: guard-limit-600

## 1. The limit (design D1)

- [x] 1.1 `scripts/guard.py`: `CHECK_TIMEOUT_SECONDS = 600.0`.
      Verify: `uv run pytest scripts/tests/test_guard_commit_rules.py scripts/tests/test_guard_docs.py` fails on
      the docs phrase before 2.1, and passes after it.

## 2. Docs (D2)

- [x] 2.1 `docs/development-workflow.md`, "What a commit runs": "after 10 minutes", and the agent note reworded.
      Both limits are 600 s, so a commit whose check may take minutes (troupe's, about 7 minutes after troupe#587)
      runs with `run_in_background`, which keeps the guard's timeout message.
      Verify: `uv run pytest scripts/tests/test_guard_docs.py` passes.

## 3. Check and delivery

- [x] 3.1 Run `uv run scripts/check.py` on the finished branch and record the result.
      Result (2026-12-03, load about 20): all gates passed; tests 4423 passed, 26 skipped in 254 s; tflint skipped
      locally (not installed), CI runs it.
- [x] 3.2 The PR's plan shows `scripts/guard.py` changed in troupe and website and nothing else: 0 to add, 2 to
      change, 0 to destroy. Record the plan run's link.
      Result on 87ccceb: "Plan: 0 to add, 2 to change, 0 to destroy", updating `scripts/guard.py` in place in troupe
      and website, nothing else: https://github.com/troupe-run/infrastructure/actions/runs/47023251619
