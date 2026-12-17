# Tasks

## 1. The check's failure names the owner's route

- [x] 1.1 Pass the pull request number (`NUMBER`, as the other steps name it) to the step "Did the review of this head complete?", and make `unreviewed()` name `gh pr merge <n> -R <repository> --rebase --admin`, filled in only from a valid number and `troupe-run/<name>` repository, as the owner's route after reviewing by hand, saying auto-merge stays blocked. Verify: new tests in `scripts/tests/test_claude_review_owner_route.py` (their own file, since `test_claude_review_workflow.py` is at its size ceiling) fail before the edit, then pass: #602's values give the filled-in command, and missing or malformed values give the placeholders. The existing coverage-failure tests still pass.

## 2. The workflow doc names the route

- [x] 2.1 In `docs/development-workflow.md`, "Claude's review", name the command, say it's owner-only (the guard's `owner-only` rule) and that an armed auto-merge stays BLOCKED until then, and link README's "The owner's bypass works only on pull requests". Replace "Until #280 carries coverage across a pull request's runs, each run reads all of the code again" with a plain statement that each run reads all of the code again. Verify: `grep -n "rebase --admin" docs/development-workflow.md` shows the line, and `grep -n "Until #280 carries" docs/development-workflow.md` shows nothing.

## 3. Integration

- [x] 3.1 `openspec validate document-coverage-bypass-route --strict` passes, and `uv run scripts/check.py` passes in the commit hook (infrastructure slot through the coordinator).

## Workflow follow-up

- Draft PR closing #280 (a plan-pr: `claude-review.yml` is delivered to troupe, website and claude-plugins).
- Archive amended into the last implementation commit once the review is clean, while still a draft; then ready-to-queue to the coordinator.
- #280's closing comment says the gate was kept as it is, and why: it links the evidence comment, gives the 11-17 of 30 replay, and says the single-run rule wouldn't have saved the bypasses and would weaken the gate to one line of a diff.
