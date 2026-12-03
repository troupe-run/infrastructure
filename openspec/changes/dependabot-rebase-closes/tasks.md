# Tasks

## 1. The conditions

- [x] 1.1 Record the fields of real troupe runs in `scripts/tests/fixtures/dependabot-dispatch/runs.json`: `name`,
  `path` and `event` of the "Dependabot Updates" run 47064980200 (started by `@dependabot rebase` on #574), and of
  the CI, `guard` and `claude review` runs on that pull request, taken from `gh api` (design D2). Say where they came
  from in the fixture directory's README.
  Verify the fixture's Dependabot run has a per-update title, not "Dependabot Updates".
- [x] 1.2 Add tests to `scripts/tests/test_dependabot_dispatch_workflow.py` that evaluate both jobs' `if:`s with
  `test_tofu_merge_group.evaluate` for each recorded run and for a `pull_request_target` label event, in troupe and
  in infrastructure: in troupe the Dependabot run starts only `dependabot-issues`, every other run and the label event
  only auto-merge; in infrastructure neither job runs.
  Verify they fail on main's `dependabot-dispatch.yml` (the Dependabot run starts auto-merge, not `dependabot-issues`).
- [x] 1.3 Change both `if:`s in `.github/workflows/dependabot-dispatch.yml` to choose by
  `github.event.workflow_run.path` (design D1), update the pinned text in the tests, and say in the header comment
  why the path and not the name. Add a broken-form case for a condition on `workflow_run.name`.
  Verify the new tests pass, and `uv run scripts/check.py` passes.

## 2. Delivery

- [ ] 2.1 Check the delivery reaches troupe and website: CI's `deliveries` job lists both as changed by this file
  only, and both `delivery preview` legs pass.
  Verify on the pull request's run, and the plan of `main` updates `dependabot-dispatch.yml` in troupe and website and
  nothing else (expected counts given to the owner with the approval request).

## Workflow follow-up

- Archive the change on the branch before merging.
- After the apply: a real `@dependabot rebase` on troupe #618. Its "Dependabot Updates" run's dispatch runs
  `start dependabot-issues` (not skipped), a `dependabot-issues` run starts on infrastructure's `main`, the closing
  line is back and `guard` is green. Record the runs on #466.
