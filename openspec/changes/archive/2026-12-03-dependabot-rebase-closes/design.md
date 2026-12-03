# Design

## Context

`dependabot-dispatch.yml` is delivered to troupe and website. It triggers on `workflow_run` of "Dependabot Updates",
CI, `guard` and `claude review` (the `workflows:` filter matches the workflow's name), and on `pull_request_target`
label changes. Its two jobs, `start dependabot-issues` and `start auto-merge`, each start one workflow on
infrastructure's `main`; their `if:`s are the only expressions that read the event (dependabot-issues-on-events design
D1, D2; auto-merge design D8). Since dccbdcd they choose by `github.event.workflow_run.name`, which is the run's title.

What a Dependabot run looks like, from troupe's API (run 47064980200, started by `@dependabot rebase` on #574):
`name` "uv in / for pyyaml - Update #1751415584", `path` "dynamic/dependabot/dependabot-updates", `event` "dynamic".
CI's, guard's and the review's runs have their workflow's name as `name` and `.github/workflows/<file>` as `path`.
The `workflow_run` event's `workflow_run` object is the same run object the API returns.

## Goals / Non-Goals

**Goals:**
- Each Dependabot run in troupe and website starts `dependabot-issues`, and not auto-merge; every other run the file
  triggers on starts auto-merge, as the spec already says.
- A test that would have caught this: conditions checked against real runs' fields, not only pinned as text.

**Non-Goals:**
- Starting `dependabot-issues` on pull request events (an edit or push by Dependabot). The comment-triggered rebase
  does start a "Dependabot Updates" run, so the existing trigger covers it once the condition is right.
- Changing what the dispatch sends (no inputs, `main`) or its credentials.
- `rerun-capacity.yml`, whose `name` comparison is against CI's run, titled with the workflow's name.

## Decisions

### D1. Match the run's workflow file, `workflow_run.path`

`start dependabot-issues` runs when `github.event.workflow_run.path == 'dynamic/dependabot/dependabot-updates'`, and
`start auto-merge` when the event is `pull_request_target` or the path is anything else. The path names the workflow,
GitHub sets it, and it's the same for every Dependabot run whatever started it (schedule, a rebase comment, a
security update).

Alternatives:
- `workflow_run.event == 'dynamic'`: other GitHub-run workflows (CodeQL default setup, Copilot) are `dynamic` too.
  Not triggered here today, but the path says exactly which one.
- `workflow_run.workflow_id`: a number that differs per repository, so the delivered file couldn't hold it.
- Drop the condition, as before dccbdcd: both jobs would then run on every event, starting `dependabot-issues` on
  every CI run.

### D2. Test conditions against recorded runs

A fixture holds the `name`, `path` and `event` of real troupe runs: the Dependabot run above, and a CI, `guard` and
`claude review` run on a Dependabot pull request. The tests evaluate each job's `if:` with
`test_tofu_merge_group.evaluate`, as GitHub does, in troupe and in infrastructure, for each of them and for a
`pull_request_target` label event: exactly one job runs in troupe and website, none in infrastructure. The existing
text pin of each `if:` stays, so a change to them is deliberate. On main's file the Dependabot case fails.

## Risks / Trade-offs

- [GitHub renames the dynamic path] → The dispatch would stop again, silently except for the backstop's "missed
  events" report. The daily backstop still restores every line, and the miss report names them. Accepted: the path
  has been stable since the first recorded run, and a broader match (D1) would start the wrong workflow.
- [Only the real event proves it] → The fixture is the API's run object, which the event carries; the evidence is a
  real `@dependabot rebase` on troupe #618 after the delivery, with the dispatch's `start dependabot-issues` job run
  and the line restored.
