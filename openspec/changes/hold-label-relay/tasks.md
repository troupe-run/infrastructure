# Tasks

## 1. Before changing anything

- [ ] 1.1 Probe on a throwaway repository, `troupe-run/infra-probe-hold-label` (public, no Actions policy), the three
  points in design D5. (a) A `pull_request_target` label run concludes `startup_failure`. (b) A `hold` label on a
  same-repository pull request runs the relay to `success`, and its completion starts a `workflow_run` listener on
  main whose job reaches a main-only environment. Another label's relay run is `skipped`, and so is the listener's
  job for it. (c) A pull request whose branch predates the relay file still relays. Record the run ids here, and
  delete the repository afterwards.
- [ ] 1.2 Record the probe's relay runs as fixtures in `scripts/tests/fixtures/automation-events/`, as the API returns
  them as a `workflow_run`'s run: a `success` for `hold` and a `skipped` for another label. Update the fixtures README
  to say where they came from. Verified by the tests in 2.1 and 3.1 reading them.

## 2. The relay and the dispatcher

- [ ] 2.1 Tests first. A new `scripts/tests/test_hold_label_workflow.py` pins the relay (design D1): triggers exactly
  `pull_request` `[labeled, unlabeled]`, `permissions: {}`, no environment, no `secrets.` or `vars.`, one job whose
  `if:` is `IS_HOLD`, which runs for the `hold` fixtures and not for the others, and the delivered-file header. In
  `scripts/tests/test_dependabot_dispatch_workflow.py`: no `pull_request_target` trigger, "hold label" in
  `workflow_run.workflows`, the auto-merge job's `if:` without the label clause, and that job starting for the relay's
  `success` run and being skipped for its `skipped` run (D2). See them fail.
- [ ] 2.2 Add `.github/workflows/hold-label.yml` and change `.github/workflows/dependabot-dispatch.yml` (triggers,
  the `if:`, the header comment). Add `hold-label.yml` to `guard_files` in `tofu/guard_delivery.tf`, with its comment.
  The tests in 2.1 and `scripts/tests/test_delivery_targets.py` pass.

## 3. auto-merge in infrastructure

- [ ] 3.1 Tests first in `scripts/tests/test_auto_merge_workflow.py`: no `pull_request_target` trigger, "hold label"
  in `workflow_run.workflows`, the job's `if:` without the label clause, and the job starting for the relay's
  `success` run and being skipped for its `skipped` run (spec: auto-merge, the new requirement's scenarios). The
  label tables in `scripts/tests/automation_events.py` move from label events to the relay's runs. See them fail.
- [ ] 3.2 Change `.github/workflows/auto-merge.yml`'s triggers, `if:` and header comment. The tests in 3.1 pass.

## 4. The class check

- [ ] 4.1 A new test (design D4) fails for a workflow on `pull_request_target` that no declared, active policy in
  `oob/actions-policies.json` allows, and for a delivered workflow on it whatever the policies say, naming the file
  and the fix. Show both failures with temporary in-test fixtures, and show that `tofu-pr-plan.yml` is the one
  workflow found today and passes.

## 5. Docs and the whole

- [ ] 5.1 Update what describes the label path. `docs/pull-requests.md` "Auto-merge" and the README's mentions of the
  label trigger say a `hold` change reaches the evaluator through the "hold label" run. Keep
  `docs/development-workflow.md` within its size ceiling. Verified by
  `grep -rn "pull_request_target" README.md docs .github/workflows`, which shows only tofu-pr-plan's, tofu.yml's
  comment and the class check's account.
- [ ] 5.2 `openspec validate hold-label-relay --strict` passes, and `uv run scripts/check.py` passes (the full check,
  through the coordinator's slot).
- [ ] 5.3 The PR body names the expected plan: for each of troupe, website and claude-plugins, `hold-label.yml`
  created, `dependabot-dispatch.yml` updated and `.github/guard-delivery.json` updated, and nothing else.

## Workflow follow-up

- Check the PR's posted plan against 5.3 before the owner approves it.
- After the merge and the apply, add `hold` to a pull request in a target, then remove it. Record on #595 the relay,
  dispatcher and `auto-merge.yml` run ids, and that the evaluator ran. Then check the first full UTC day's runs in
  the three targets for `startup_failure`.
