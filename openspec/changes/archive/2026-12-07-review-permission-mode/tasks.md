# Tasks

## 1. Prove the mode

- [x] 1.1 Probe with `claude -p` locally, in a scratch directory (design D4). Use the review's `--setting-sources user`
  and `--allowedTools` three ways: `auto`; `auto` then `dontAsk`; and `dontAsk` with a listed Read. Verify: `auto`
  runs `echo probe`; `auto` then `dontAsk` refuses it and lists it in `permission_denials`; the listed Read still
  works. Record the CLI version and results here.
  Result (Claude Code 2.1.336, 2026-12-07, asked to run `echo probe-527 > ran.txt` with Bash):
  - `--permission-mode auto`: the command ran (`ran.txt` written), and `permission_denials` was empty.
  - `--permission-mode auto --permission-mode dontAsk`: refused and not run; `permission_denials` listed
    `Bash {"command": "echo probe-527 > ran.txt", ...}`.
  - `--permission-mode dontAsk` with `Read(./**)` listed: Read returned the file, and there were no denials.

## 2. The workflow and its test

- [x] 2.1 Test first (design D2): in `scripts/tests/test_claude_review_workflow.py`, read `--permission-mode` in
  `claude_args()`, fail unless there is exactly one `--permission-mode dontAsk`, and add `settings` to
  `REFUSED_INPUTS`. Add mutation tests for no mode, `auto`, `bypassPermissions`, the `=` form, two flags and a
  `settings` input. Verify the new tests fail against the current workflow, naming the missing mode.
  Result: before 2.2, `test_the_workflow_is_as_designed` failed with "Claude's permission mode is set by [], not once
  by '--permission-mode dontAsk'" for each session job, and the mutation cases failed because the flag wasn't there
  to rewrite.
- [x] 2.2 Add `--permission-mode dontAsk` to `claude_args` in `.github/workflows/claude-review.yml`, with a comment
  citing this change and claude-code-action 1.0.273 (design D1). Verify the tests from 2.1 pass.
- [x] 2.3 Prompt (design D3): name every restored path, say `.claude-pr/` isn't part of the tree, and say the review
  runs no tests, checks or other code. Add the sentences to the checked prompt sentences, and add a test that the
  prompt names each entry of the plan step's `RESTORED`. Verify the test fails when one path is dropped from the
  prompt, and passes on the finished workflow.
  Result: `RESTORED` is read from the plan step (`restored_problems`). The mutation cases that drop `.husky/` or
  `CLAUDE.local.md` from the prompt, add `.vscode` to `RESTORED`, or rename `RESTORED` each fail with the named problem.
  `test_claude_review_workflow.py`: 571 passed; ruff and `mypy --strict` are clean.

## 3. Spec and docs

- [x] 3.1 `docs/development-workflow.md`, "Claude's review": what the review can run (its listed tools only, in
  `dontAsk`, set by the workflow because the action defaults to `auto` since 1.0.273), that tests and checks are
  CI's, and what `.claude-pr/` is. Verify `test_guard_docs.py` passes.
  Result: a paragraph "What the review runs" before "A change to the review tests itself", kept within the file's
  `size.allow` ceiling;
  `test_guard_docs.py`: 7 passed.
- [x] 3.2 Verify `openspec validate review-permission-mode --strict` passes.
  Result: "Change 'review-permission-mode' is valid".

## 4. Checks and delivery

- [x] 4.1 Run `uv run scripts/check.py` on the finished branch and record the result.
  Result: the guard's pre-commit check of fab9073f passed every gate: 4,790 tests passed, 25 skipped; ruff, `mypy
  --strict`, size (after trimming the docs and the test file under their `size.allow` ceilings), `tofu validate`.
- [x] 4.2 Delivered file (design, Migration Plan): verify `test_delivery_targets.py` passes, and that a local plan
  shows `.github/workflows/claude-review.yml` changing in **troupe**, **website** and **claude-plugins**, one change
  per target, and nothing else of this change's. Record the plan's summary line.
  Result: the owner ran the local plan from this worktree on branch `review-permission-mode` (2026-12-07, 21:24
  AEST), after two local 1Password timeouts here. "Plan: 0 to add, 3 to change, 0 to destroy." All three changes are
  `github_repository_file.guard[...]`, updated in place: `claude-plugins:`, `troupe:` and
  `website:.github/workflows/claude-review.yml`. Each one's content changes, and its commit message moves from
  "deliver .github/workflows/claude-review.yml 761e69db959e" to "… 1f24dce0152e from troupe-run/infrastructure".
  Nothing else changes.

## Workflow follow-up

- Draft PR `Closes #527`; check that its own review's log names any refused call, and that its summary claims no
  test run. Act on the review, mark it ready, and the owner approves the PR's plan run.
- Archive on the branch before merging (`/openspec-archive-change`).
- After the merge, the owner approves main's plan. Check that troupe, website and claude-plugins got delivery
  commits, and that each one's next review logs its denials.
