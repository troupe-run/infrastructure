# Tasks

This change is step 1 of design D7: its pull request closes #507, a sub-issue of #505. Step 2 is #506, whose pull request closes #505.

## 1. Remaining GitHub behaviour, probed first

- [x] 1.1 In troupe-run/infra-probe-prt-env, add a ruleset that requires a check, and make two same-named runs of it on
  one pull request: one that succeeds and one that fails, then one that succeeds and one waiting for approval. Record
  in design D7 whether GitHub lets the pull request merge. Verify: the pull request's merge box (`gh pr view --json
  mergeStateStatus,statusCheckRollup`) for each case.
- [x] 1.2 In the probe, check that a `pull_request_target` job with `environment: ${{ needs.x.outputs.env || 'fallback' }}`
  takes the fallback when `x` fails, and that checking out `refs/pull/<n>/merge` by its SHA works there. Verify: the
  runs' logs, recorded in design D2.
- [x] 1.3 List `repos/troupe-run/infrastructure/actions/policies?has_parents=true` with a token like the drift job's
  (the infrastructure App, `administration: read`), or record that it needs another permission. Verify: the response
  or the 403's message, recorded in design D6. Done (owner): this session can't mint that token, since the App's key
  is in 1Password and the plan environments. GitHub's permissions table lists Administration write for the org-level
  list. The owner chose (2026-12-06) to ship with the read-only token and let the first CI drift run answer, with a 403
  failing loudly (design D6, open question).

## 2. Routing (`scripts/plan_route.py`)

- [x] 2.1 Write tests first for each rule in design D3: member and non-member associations, a fork, the paths that
  wait for the owner, a merge commit that can't be read, a draft, Dependabot, and a pull request that needs no plan.
  Verify: they fail before 2.2. Done: `scripts/tests/test_plan_route.py` was written before `plan_route.py` existed
  (it couldn't import). Forks became "not planned" after the owner's decision (2026-12-06), and the first version's
  `.tf` pattern tests were replaced in 2.4.
- [x] 2.2 Implement `plan_route.py`: it reads the event, the merge commit's changed paths and symlinks against its
  first parent, and `plan_needed.py`'s rules, and outputs `plan`, `environment`, `sha` and `reasons`, plus a summary.
  Verify: the tests pass, and `mypy --strict` and ruff are clean. (The first version also read the `.tf` diff and
  the credential names; 2.4 dropped both.)
- [x] 2.3 Add a differential test: across `plan_needed.py`'s existing cases, `plan_route.py`'s `plan` equals
  `plan_needed.py`'s answer. Verify: the test passes on the new code. Done: a parametrized
  test over plan_needed's cases, and hypothesis property tests over generated paths and associations (78 pass).

- [x] 2.4 Act on Claude's review of #508 and the owner's decision (2026-12-06, option B): replace the `.tf` patterns
  with the data-file rule of design D3, read paths with `-z`, send symlinks to the owner, escape paths in reasons,
  and add the test that `main`'s `.tf` code reads no file whose name a data file can set. Record the
  `file("/proc/self/environ")` finding and why the pattern list was rejected. Verify: the new tests fail on the
  pattern version (18 of 19 did before B, against paths git quotes, override files, settings blocks and symlinks),
  and the plan_route tests, `mypy --strict` and ruff pass. The review of that push asked for one more: the route
  refuses a merge commit that isn't on the event's head, and the fetch waits for GitHub to remake it (design D2).

## 3. The workflow

- [x] 3.1 Add `.github/workflows/tofu-pr-plan.yml` (design D1, D2, D4): `pull_request_target` only, a per-pull-request
  concurrency group that cancels, the `route` job named `does it need a plan?` with no environment, and `plan (pull
  request)` in the routed environment with `plan-pr` as the fallback. It checks out the routed SHA, runs `-lockfile=readonly`
  on the member route, turns `setup-uv` caching off, and keeps today's steps. Verify: its workflow tests (3.2) pass.
- [x] 3.2 Add `scripts/tests/test_tofu_pr_plan_workflow.py`, modelled on `test_tofu_drafts.py` and
  `test_tofu_dependabot.py`. It checks that the only trigger is `pull_request_target`, that `route` has no environment
  or secrets and runs nothing from the pull request's checkout, the fallback environment, the pinned SHA, the
  read-only lock on the member route, the permissions, and the check name `plan (pull request)`. Verify: each test
  fails when its property is broken (a mutation by hand, recorded here).
  Done: `BREAKS` in the test breaks each property in a copy of the workflow and asserts its check then fails (16
  cases, with the head check); 25 tests pass.
- [x] 3.3 Update `tofu.yml`'s header and `pr-plan` comments to say the new workflow plans pull requests and
  `pr-plan` stays only until step 2. Verify: `uv run scripts/check.py` passes.

## 4. Environment and drift check

- [x] 4.1 Add `plan-pr-member` (`approval = false`, `main_only = true`) to `tofu/environments.tf`, with its comment
  table updated, and extend `test_main_only_environments.py` to cover it. Verify: the test passes, and `tofu fmt`,
  `tofu validate` and tflint are clean.
- [x] 4.2 Add `oob/actions-policies.json` (design D6), the `actions policies` check in `scripts/oob.py`, its tests,
  and a row in `oob/README.md`. Verify: the oob tests pass, and `uv run scripts/oob.py` reports the policy as
  missing (it isn't created until after the merge). Done:
  `actions policies: 'pull request plan' is declared but missing on GitHub`, the only difference. The real read path
  was checked against the probe's policy: the list gives null conditions and rules, so each is read by its link.

## 5. Docs

- [x] 5.1 Update `docs/development-workflow.md` (marking ready, and the Dependabot paragraph), `README.md` ("Changing
  the org", the environments table and the approval note), `docs/standard-changes.md` (the one-approval advice) and
  `CLAUDE.md` step 5. Say which pull requests wait for the owner and why, the threat model in one paragraph, the
  owner's one-time policy command, and the public membership it relies on. Verify: `uv run scripts/check.py` passes,
  and a grep for `plan-pr` shows no text that says every pull request waits. Done: all gates
  passed; the grep's remaining hits name `plan-pr` as the owner's route only.

## 6. Evidence

- [x] 6.2 Raise the step 2 issue (on the board): remove `changes` and the `pull_request` trigger from `tofu.yml`, keep
  its `merge_group` report, make `plan-pr` main-only, and close #505. It says what it arose from. Verify: `gh issue view
  <n> --json projectItems`. Done: troupe-run/infrastructure#506, on the board as Todo.

## Workflow follow-up

- The pull request's own plan (through `tofu.yml`'s `pr-plan`, after the owner's approval) should show one
  environment, `plan-pr-member`, created and nothing else; no delivered file changes, so troupe and website get
  nothing. The change is archived before that plan runs, so one approval covers the archived head, and the plan is
  quoted in the pull request's description once it's posted (orchestrator, 2026-12-06). This was task 6.1; it isn't
  ticked here because its evidence comes after the archive.

- After the merge and apply: the owner sets `plan-pr-member`'s secrets, creates the Actions policy (design D6), and
  runs `uv run scripts/oob.py`.
- The step 2 pull request is the first live check: its new `plan (pull request)` posts a plan with no approval.
- Delete troupe-run/infra-probe-prt-env once step 2 merges.
