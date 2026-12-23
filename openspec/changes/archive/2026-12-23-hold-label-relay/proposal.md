# Proposal

## Why

Since 2026-12-03, every label-change run of `dependabot-dispatch.yml` in troupe, website and claude-plugins has
failed at startup, so a `hold` label there never starts auto-merge straight away (#595). The runs' annotation names
the cause: "GitHub restricts `pull_request_target` on public repositories by default. To allow the event trigger,
configure an Actions policy." The three targets have no Actions policy. infrastructure has one, for
`tofu-pr-plan.yml`, and that one policy is what lets its other `pull_request_target` workflows start. auto-merge.yml's
two startup failures there came on 2026-12-06, before the policy was created (cause recorded on #595).

The owner chose to stop using the event in delivered files rather than add a policy in each target (2026-12-23,
option A). A delivered file then needs nothing set up by hand in a repository it reaches.

## What Changes

- **A new delivered workflow, `hold-label.yml` ("hold label"),** runs on `pull_request` `labeled` and `unlabeled`. It
  has no permissions, no secrets and no environment. Its one job runs only when the label is `hold`, and does nothing
  but succeed. Its conclusion is the signal: `success` for a `hold` change, `skipped` for any other label.
- **dependabot-dispatch.yml drops `pull_request_target`** and lists "hold label" among the workflows whose completion
  starts it. Its auto-merge job is then started by a run that can change a verdict, under the condition it already
  uses: a `hold` change's successful run starts it, and another label's skipped run doesn't. main's copy still holds
  the environment and the dispatch App's key, as for every other `workflow_run`.
- **infrastructure's auto-merge.yml drops `pull_request_target` too** and lists "hold label" among its `workflow_run`
  workflows. It no longer depends on tofu-pr-plan's policy happening to lift GitHub's block.
- **A check guards the class.** A test fails when any workflow here triggers on `pull_request_target` unless
  `oob/actions-policies.json` declares a policy allowing that event for that workflow, and fails for any delivered
  workflow that triggers on it, since a target holds no policy. Today only `tofu-pr-plan.yml` qualifies.
- **Shown working after delivery:** a `hold` label change in a target starts auto-merge, and a day's runs in the
  targets show no `startup_failure`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `dependency-updates`: the dispatcher learns of a `hold` change from the "hold label" workflow's completed run, not
  from `pull_request_target`, and never triggers on that event.
- `auto-merge`: in infrastructure, a `hold` label change reaches the evaluator the same way.
- `guard-delivery`: no delivered workflow triggers on `pull_request_target`, and a workflow kept here does only when
  a declared event policy allows it. (Placed here, not in ci-apply, whose spec is at its size limit.)

## Impact

- `.github/workflows/hold-label.yml` (new), `.github/workflows/dependabot-dispatch.yml`,
  `.github/workflows/auto-merge.yml`, and their tests (`scripts/tests/test_dependabot_dispatch_workflow.py`,
  `scripts/tests/test_auto_merge_workflow.py`, `scripts/tests/automation_events.py` and its fixtures), plus a new
  test for the `pull_request_target` rule.
- `tofu/guard_delivery.tf`: `hold-label.yml` joins the guard's files. The delivery reaches every target in
  `guard_targets`: **troupe, website and claude-plugins**. Each gets the new `hold-label.yml`, the changed
  `dependabot-dispatch.yml`, its regenerated `.github/guard-delivery.json`, and its regenerated
  `.github/dependabot.yml` (`tofu/dependabot/<repo>.yml`), whose Actions entry leaves delivered workflows out. So the
  plan shows four changes per target.
- Docs that describe the label path (workflow headers, README where it names `pull_request_target`).
- No Actions policy is added or changed. infrastructure's "pull request plan" policy stays as declared.
