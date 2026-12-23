# Tasks

## 1. Before changing anything

- [x] 1.1 Probe on a throwaway repository, `troupe-run/infra-probe-hold-label` (public, no Actions policy), the three
  points in design D5. (a) A `pull_request_target` label run concludes `startup_failure`. (b) A `hold` label on a
  same-repository pull request runs the relay to `success`, and its completion starts a `workflow_run` listener on
  main whose job reaches a main-only environment. Another label's relay run is `skipped`, and so is the listener's
  job for it. (c) A pull request whose branch predates the relay file still relays. Record the run ids here, and
  delete the repository afterwards.
  Done 2026-12-23. The repository had no Actions policy (`actions/policies` total 0), a main-only environment
  `keyed` with a secret, and a relay, a listener on its completion using `keyed`, and a `pull_request_target`
  control:
  - (a) every label change's control run concluded `startup_failure` (51335228436, 51335283304, 51335336070,
    51335697003).
  - (b) `hold` added on #1 (branch `new`): relay 51335228380 `success`, then listener 51335269926 `success`, whose
    log reads `ref=refs/heads/main secret-set=true`. `other` added on #1: relay 51335283212 `skipped`, then
    listener 51335294013 `skipped`. `hold` removed from #1: relay 51335696592 `success`, then listener 51335737633
    `success`.
  - (c) `hold` added on #2, branch `old`, pushed before main had any workflow: relay 51335335941 `success`, then
    listener 51335379021 `success`.
  The repository was deleted afterwards.
- [x] 1.2 Record the probe's relay runs as fixtures in `scripts/tests/fixtures/automation-events/`, as the API returns
  them as a `workflow_run`'s run: a `success` for `hold` and a `skipped` for another label. Update the fixtures README
  to say where they came from. Verified by the tests in 2.1 and 3.1 reading them.
  Done: `runs.json` gains relay runs 51335228380 (`success`) and 51335283212 (`skipped`). `labels.json`'s two
  hand-written `hold` rows are replaced by the probe's real issue events, 40426144719 (labeled) and 40426440160
  (unlabeled).

## 2. The relay and the dispatcher

- [x] 2.1 Tests first. A new `scripts/tests/test_hold_label_workflow.py` pins the relay (design D1): triggers exactly
  `pull_request` `[labeled, unlabeled]`, `permissions: {}`, no environment, no `secrets.` or `vars.`, one job whose
  `if:` is `IS_HOLD`, which runs for the `hold` fixtures and not for the others, and the delivered-file header. In
  `scripts/tests/test_dependabot_dispatch_workflow.py`: no `pull_request_target` trigger, "hold label" in
  `workflow_run.workflows`, the auto-merge job's `if:` without the label clause, and that job starting for the relay's
  `success` run and being skipped for its `skipped` run (D2). See them fail.
  Seen failing, with 3.1's: 23 failed, 173 passed. All 19 of the relay's tests failed (no file yet), and the
  dispatcher's pinned triggers and the trigger-departure case failed. The relay-run cases passed before any
  workflow change, as D2 says: the auto-merge job's condition already reads a `pull_request` run that way.
- [x] 2.2 Add `.github/workflows/hold-label.yml` and change `.github/workflows/dependabot-dispatch.yml` (triggers,
  the `if:`, the header comment). Add `hold-label.yml` to `guard_files` in `tofu/guard_delivery.tf`, with its comment.
  Regenerate the targets' Dependabot configs (`uv run scripts/dependabot_config.py`). The tests in 2.1,
  `scripts/tests/test_delivery_targets.py` and `scripts/tests/test_dependabot_config.py` pass.
  The four workflow test files: 153 passed. The delivery, Dependabot config, protected-scripts and related tests
  (ten files): 365 passed.
  Added at the coordinator's request (2026-12-23): two tests that pin the listeners. Each reads only
  `github.event_name` and the run's `path`, `conclusion` and `event`, with no head ref or artifact, and checks out
  nothing but `main` (the dispatcher nothing at all). 23 passed. A listener reading `workflow_run.head_sha` is
  caught.

## 3. auto-merge in infrastructure

- [x] 3.1 Tests first in `scripts/tests/test_auto_merge_workflow.py`: no `pull_request_target` trigger, "hold label"
  in `workflow_run.workflows`, the job's `if:` without the label clause, and the job starting for the relay's
  `success` run and being skipped for its `skipped` run (spec: auto-merge, the new requirement's scenarios). The
  label tables in `scripts/tests/automation_events.py` move from label events to the relay's runs. See them fail.
  Seen failing in the same run as 2.1: the pinned triggers and `if:`, and the trigger-departure case.
  `automation_events.py` now counts the relay among `VERDICT_WORKFLOWS`, with its `success` and `skipped` runs in
  `STARTS_THE_EVALUATOR`, and `LABELS` now feeds the relay's own `if:`.
- [x] 3.2 Change `.github/workflows/auto-merge.yml`'s triggers, `if:` and header comment. The tests in 3.1 pass.
  The four workflow test files: 196 passed.

## 4. The class check

- [x] 4.1 A new test (design D4) fails for a workflow on `pull_request_target` that no declared, active policy in
  `oob/actions-policies.json` allows, and for a delivered workflow on it whatever the policies say, naming the file
  and the fix. Show both failures with temporary in-test fixtures, and show that `tofu-pr-plan.yml` is the one
  workflow found today and passes.
  `scripts/tests/test_pull_request_target_policy.py`: 6 passed, tagged `oob` and `tofu` for what it reads. The
  delivered and undeclared cases are tested with in-test workflow and policy data. Run against main's
  `auto-merge.yml` and `dependabot-dispatch.yml`, it reports both: auto-merge.yml as allowed by no declared policy,
  and dependabot-dispatch.yml as delivered, each with the fix.

## 5. Docs and the whole

- [x] 5.1 Update what describes the label path. `docs/pull-requests.md` "Auto-merge" and the README's mentions of the
  label trigger say a `hold` change reaches the evaluator through the "hold label" run. Keep
  `docs/development-workflow.md` within its size ceiling. Verified by
  `grep -rn "pull_request_target" README.md docs .github/workflows`, which shows only tofu-pr-plan's, tofu.yml's
  comment and the class check's account.
  Done: `docs/pull-requests.md` "When it runs", the README's auto-merge row (which now names `hold-label.yml`) and its
  event-policy paragraph, which names the new check. `docs/development-workflow.md` didn't need a change. The grep
  shows only tofu-pr-plan.yml, tofu.yml's comment, the README's account of the plan's policy and the new check, and
  the three changed workflows' headers, each saying why it doesn't use the event.
- [x] 5.2 `openspec validate hold-label-relay --strict` passes, and `uv run scripts/check.py` passes (the full check,
  through the coordinator's slot).
  Strict validation passes. The full check, run by 28688810's commit hook: all gates passed, 5591 passed, 25
  skipped. The first try failed one test, `test_every_file_the_guard_delivers_needs_them`, until
  `scripts/guard_tests_needed.py` listed `hold-label.yml`.
- [x] 5.3 The PR body names the expected plan: for each of troupe, website and claude-plugins, `hold-label.yml`
  created, and `dependabot-dispatch.yml`, `.github/guard-delivery.json` and `.github/dependabot.yml` updated, and
  nothing else.
  Done: the PR body's "Expected plan" lists those four per target.

## Workflow follow-up

- Check the PR's posted plan against 5.3 before the owner approves it.
- After the merge and the apply, add `hold` to a pull request in a target, then remove it. Record on #595 the relay,
  dispatcher and `auto-merge.yml` run ids, and that the evaluator ran. Then check the first full UTC day's runs in
  the three targets for `startup_failure`.
