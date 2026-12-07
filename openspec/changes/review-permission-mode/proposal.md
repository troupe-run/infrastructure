# Proposal: review-permission-mode

## Why

On troupe-run/claude-plugins#1, Claude's review reported a test failing that passes in CI:
`test_openspecs_generated_skills_in_this_repository_are_valid_and_each_checked_once` found 12 skills where it
expects 6, because the review's checkout holds the pull request's copies of the restored paths under `.claude-pr/`
as well as the base's (#527). The review shouldn't have been able to run the test at all. Its tools are only `gh pr
diff`, `gh pr view`, `gh issue view`, Read, Grep, Glob and the inline comment (claude-pr-review design D4, D8).
claude-code-action 1.0.273 (anthropics/claude-code-action#2004) started adding `--permission-mode auto` to agent
mode when no `settings` input sets a mode. The Dependabot bump from 1.0.271 to 1.0.276 brought that in, so every
review since has run in auto mode. In auto mode a classifier approves calls outside `--allowedTools`. So the review
ran the pull request's own code (`uv run scripts/check.py`) in a job that holds `CLAUDE_CODE_OAUTH_TOKEN`, and none of
the six runs logged a refusal.

## What Changes

- `claude-review.yml` pins the review's permission mode: `--permission-mode dontAsk` in `claude_args`, which comes
  after the action's own arguments and so wins. Only the listed tools run. Anything else is refused and named in the
  run's log by the existing denial report. The review never runs the pull request's code. Tests and checks are CI's
  job.
- The workflow test pins the mode: exactly one `--permission-mode`, set to `dontAsk`, and no `settings` input that
  could set another.
- The prompt says the review doesn't run tests or checks (CI does), and that `.claude-pr/` holds the pull request's
  copies of the restored paths. Those copies aren't part of the repository's tree, so a count or walk of the tree
  with Grep or Glob leaves them out. The prompt names all the restored paths, not only `CLAUDE.md` and `.claude/`.
- The pr-review spec and `docs/development-workflow.md` say both.
- `RESTORED` and `RESTORED_TO`, and the action's restore itself, are unchanged (#274).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pr-review`: two ADDED requirements. The review runs only its listed tools, whatever the action defaults to. The
  review treats `.claude-pr/` as the action's copy, not as part of the tree.

## Impact

- `.github/workflows/claude-review.yml`: `claude_args` and the prompt. It's a delivered file, so the change reaches
  every target in `guard_targets` (`tofu/guard_delivery.tf`): **troupe**, **website** and **claude-plugins**, each
  through a plan the owner approves. The plan shows one change per target, to `.github/workflows/claude-review.yml`.
- `scripts/tests/test_claude_review_workflow.py`: the permission-mode check, and the new prompt sentences.
- `openspec/specs/pr-review/spec.md`, through this change's delta.
- `docs/development-workflow.md`, "Claude's review".
- Reviews no longer run tests. A summary that reported a local test run now leaves that to CI's `check`, which every
  governed repository already requires.
