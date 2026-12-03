# Proposal: the dispatcher starts dependabot-issues on Dependabot's runs again

## Why

Since 2026-11-19 no Dependabot run in troupe or website has started `dependabot-issues`, so a Dependabot pull request
that loses its `Closes #<n>` line keeps a red guard until the 04:37 UTC backstop (#466). On 2026-12-03 the
`@dependabot rebase` comments on troupe #574 and #617–#621 each started a "Dependabot Updates" run (e.g. 47064980200,
08:15:58), but every `dependabot-dispatch` run after them skipped `start dependabot-issues` and started auto-merge
instead. A manual dispatch (47097123751) fixed them.

The cause is the delivered `dependabot-dispatch.yml`. The auto-merge change (dccbdcd, 2026-11-19) chose between its two
jobs with `github.event.workflow_run.name == 'Dependabot Updates'`. A workflow run's `name` is the run's title, and a
Dependabot run's title is per update ("uv in / for pyyaml - Update #1751415584"), never "Dependabot Updates". The
`workflows:` filter matches the workflow's name, so the event still arrives; only the job condition is wrong. The
troupe-run-dispatch App last started `dependabot-issues` at 2026-11-18 12:37, the day before. Every Dependabot run's
title has been per update since the first one recorded (2026-10-26).

## What Changes

- `dependabot-dispatch.yml`'s two jobs choose by the run's workflow file, `github.event.workflow_run.path`, which for
  Dependabot's runs is `dynamic/dependabot/dependabot-updates`: `start dependabot-issues` on it, `start auto-merge` on
  any other completed run and on `pull_request_target`. Nothing else in the file changes, and still only the `if:`s
  read the event.
- Its tests evaluate both conditions, as GitHub does, against the fields of real runs recorded in troupe (a
  Dependabot run started by a rebase comment, CI, guard and the review), so a condition that reads a field which
  can't hold the value fails. Main's file fails them.
- The fix reaches troupe and website as a guard delivery.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `dependency-updates`: "Dependabot's runs start the workflow" gains a scenario for a rebase or recreate asked for in a
  comment, and says the run is recognised by its workflow, not its title.

## Impact

- `.github/workflows/dependabot-dispatch.yml`: the two `if:`s and the header comment.
- `scripts/tests/test_dependabot_dispatch_workflow.py`, and a fixture of recorded run fields.
- Delivered to troupe and website (`tofu/guard_delivery.tf`): the plan updates that one file in each.
- `rerun-capacity.yml` compares `workflow_run.name` to its own name (`github.workflow`). It watches CI, whose run title
  is the workflow's name on every event it runs on, so it isn't affected; not changed here.
