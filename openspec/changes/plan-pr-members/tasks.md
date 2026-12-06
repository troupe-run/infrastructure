# Tasks

This change is step 1 of design D7: its pull request is "part of #505", and step 2 closes #505.

## 1. Remaining GitHub behaviour, probed first

- [ ] 1.1 In troupe-run/infra-probe-prt-env, add a ruleset that requires a check, and make two same-named runs of it on
  one pull request: one that succeeds and one that fails, then one that succeeds and one waiting for approval. Record
  in design D7 whether GitHub lets the pull request merge. Verify: the pull request's merge box (`gh pr view --json
  mergeStateStatus,statusCheckRollup`) for each case.
- [ ] 1.2 In the probe, check that a `pull_request_target` job with `environment: ${{ needs.x.outputs.env || 'fallback' }}`
  takes the fallback when `x` fails, and that checking out `refs/pull/<n>/merge` by its SHA works there. Verify: the
  runs' logs, recorded in design D2.
- [ ] 1.3 List `repos/troupe-run/infrastructure/actions/policies?has_parents=true` with a token like the drift job's
  (the infrastructure App, `administration: read`), or record that it needs another permission. Verify: the response
  or the 403's message, recorded in design D6.

## 2. Routing (`scripts/plan_route.py`)

- [ ] 2.1 Write tests first for each rule in design D3: member and non-member associations, a fork, each
  protected path, each `.tf` pattern (each with a case that must route to `plan-pr`), a local and a remote `source`,
  an unreadable diff, a draft, Dependabot, and a pull request that needs no plan. Verify: they fail before 2.2.
- [ ] 2.2 Implement `plan_route.py`: it reads the event, the merge commit's paths and `.tf` diff against its first
  parent, and `plan_needed.py`'s rules, and outputs `plan`, `environment`, `sha` and `reasons`, plus a summary. The
  credential names come from `tofu.KEYS` and `billing_email`. Verify: the tests pass, and `mypy --strict` and ruff are
  clean.
- [ ] 2.3 Add a differential test: across `plan_needed.py`'s existing cases, `plan_route.py`'s `plan` equals
  `plan_needed.py`'s answer. Verify: the test passes on the new code.

## 3. The workflow

- [ ] 3.1 Add `.github/workflows/tofu-pr-plan.yml` (design D1, D2, D4): `pull_request_target` only, a per-pull-request
  concurrency group that cancels, the `route` job named `does it need a plan?` with no environment, and `plan (pull
  request)` in the routed environment with `plan-pr` as the fallback. It checks out the routed SHA, runs `-lockfile=readonly`
  on the member route, turns `setup-uv` caching off, and keeps today's steps. Verify: its workflow tests (3.2) pass.
- [ ] 3.2 Add `scripts/tests/test_tofu_pr_plan_workflow.py`, modelled on `test_tofu_drafts.py` and
  `test_tofu_dependabot.py`. It checks that the only trigger is `pull_request_target`, that `route` has no environment
  or secrets and runs nothing from the pull request's checkout, the fallback environment, the pinned SHA, the
  read-only lock on the member route, the permissions, and the check name `plan (pull request)`. Verify: each test
  fails when its property is broken (a mutation by hand, recorded here).
- [ ] 3.3 Update `tofu.yml`'s header and `pr-plan` comments to say the new workflow plans pull requests and
  `pr-plan` stays only until step 2. Verify: `uv run scripts/check.py` passes.

## 4. Environment and drift check

- [ ] 4.1 Add `plan-pr-member` (`approval = false`, `main_only = true`) to `tofu/environments.tf`, with its comment
  table updated, and extend `test_main_only_environments.py` to cover it. Verify: the test passes, and `tofu fmt`,
  `tofu validate` and tflint are clean.
- [ ] 4.2 Add `oob/actions-policies.json` (design D6), the `actions policies` check in `scripts/oob.py`, its tests,
  and a row in `oob/README.md`. Verify: the oob tests pass, and `uv run scripts/oob.py` reports the policy as
  missing (it isn't created until after the merge).

## 5. Docs

- [ ] 5.1 Update `docs/development-workflow.md` (marking ready, and the Dependabot paragraph), `README.md` ("Changing
  the org", the environments table and the approval note), `docs/standard-changes.md` (the one-approval advice) and
  `CLAUDE.md` step 5. Say which pull requests wait for the owner and why, the threat model in one paragraph, the
  owner's one-time policy command, and the public membership it relies on. Verify: `uv run scripts/check.py` passes,
  and a grep for `plan-pr` shows no text that says every pull request waits.

## 6. Evidence

- [ ] 6.1 The pull request's own plan (through `tofu.yml`'s `pr-plan`, after the owner's approval) shows one
  environment, `plan-pr-member`, created and nothing else. No delivered file changes, so troupe and website get
  nothing. Verify: the plan comment, quoted in the pull request.
- [ ] 6.2 Raise the step 2 issue (on the board): remove `changes` and the `pull_request` trigger from `tofu.yml`, keep
  its `merge_group` report, make `plan-pr` main-only, and close #505. It says what it arose from. Verify: `gh issue view
  <n> --json projectItems`.

## Workflow follow-up

- After the merge and apply: the owner sets `plan-pr-member`'s secrets, creates the Actions policy (design D6), and
  runs `uv run scripts/oob.py`.
- The step 2 pull request is the first live check: its new `plan (pull request)` posts a plan with no approval.
- Delete troupe-run/infra-probe-prt-env once step 2 merges.
