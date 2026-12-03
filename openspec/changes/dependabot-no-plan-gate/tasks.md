# Tasks

## 1. The skip

- [ ] 1.1 Add the `dependabot` step to `tofu.yml`'s `changes` job, take its answer in the `plan` output, and skip
  the checkout, uv and `paths` steps on it (design D1, D2). Update the file's header table and `changes`' comment.
  Verify with tests, evaluated as GitHub evaluates the conditions (`test_tofu_merge_group.evaluate`): a Dependabot
  pull request's `changes` runs only the `dependabot` step and answers `plan=false`, so `pr-plan` is skipped; a
  person's pull request runs the `paths` step and not `dependabot`; a re-run by a person (`github.actor` a person,
  author `dependabot[bot]`) still skips; the rule reads `github.event.pull_request.user.login`, never `github.actor`;
  and each broken form of the rule is named. Check the new test fails on main's `tofu.yml`.
- [ ] 1.2 Say so in `docs/development-workflow.md` ("Dependabot pull requests") and the README's "Changing the org".
  Verify `uv run scripts/check.py` passes.

## Workflow follow-up

- Archive the change on the branch before merging.
- After the merge: `@dependabot rebase` on one of #431–#433; its `plan (pull request)` is skipped, no approval is
  asked, and the required check is green. Record the run on #464.
