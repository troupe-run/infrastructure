# Tasks

## 1. Prove the mode

- [ ] 1.1 Probe with `claude -p` locally, in a scratch directory (design D4). Use the review's `--setting-sources user`
  and `--allowedTools` three ways: `auto`; `auto` then `dontAsk`; and `dontAsk` with a listed Read. Verify: `auto`
  runs `echo probe`; `auto` then `dontAsk` refuses it and lists it in `permission_denials`; the listed Read still
  works. Record the CLI version and results here.

## 2. The workflow and its test

- [ ] 2.1 Test first (design D2): in `scripts/tests/test_claude_review_workflow.py`, read `--permission-mode` in
  `claude_args()`, fail unless there is exactly one `--permission-mode dontAsk`, and add `settings` to
  `REFUSED_INPUTS`. Add mutation tests for no mode, `auto`, `bypassPermissions`, the `=` form, two flags and a
  `settings` input. Verify the new tests fail against the current workflow, naming the missing mode.
- [ ] 2.2 Add `--permission-mode dontAsk` to `claude_args` in `.github/workflows/claude-review.yml`, with a comment
  citing this change and claude-code-action 1.0.273 (design D1). Verify the tests from 2.1 pass.
- [ ] 2.3 Prompt (design D3): name every restored path, say `.claude-pr/` isn't part of the tree, and say the review
  runs no tests, checks or other code. Add the sentences to the checked prompt sentences, and add a test that the
  prompt names each entry of the plan step's `RESTORED`. Verify the test fails when one path is dropped from the
  prompt, and passes on the finished workflow.

## 3. Spec and docs

- [ ] 3.1 `docs/development-workflow.md`, "Claude's review": what the review can run (its listed tools only, in
  `dontAsk`, set by the workflow because the action defaults to `auto` since 1.0.273), that tests and checks are
  CI's, and what `.claude-pr/` is. Verify `test_guard_docs.py` passes.
- [ ] 3.2 Verify `openspec validate review-permission-mode --strict` passes.

## 4. Checks and delivery

- [ ] 4.1 Run `uv run scripts/check.py` on the finished branch and record the result.
- [ ] 4.2 Delivered file (design, Migration Plan): verify `test_delivery_targets.py` passes, and that a local plan
  shows `.github/workflows/claude-review.yml` changing in **troupe**, **website** and **claude-plugins**, one change
  per target, and nothing else of this change's. Record the plan's summary line.

## Workflow follow-up

- Draft PR `Closes #527`; check that its own review's log names any refused call, and that its summary claims no
  test run. Act on the review, mark it ready, and the owner approves the PR's plan run.
- Archive on the branch before merging (`/openspec-archive-change`).
- After the merge, the owner approves main's plan. Check that troupe, website and claude-plugins got delivery
  commits, and that each one's next review logs its denials.
