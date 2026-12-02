# Design

## Context

See proposal.md, "Why". The evidence comes from every workflow run with a failed or cancelled job (and every
re-run) in infrastructure, troupe and website from 2026-11-18 to 2026-12-02, with each runnerless job classified by
its check-run annotations:

| What GitHub says on the job | Jobs | Where |
|---|---|---|
| "The job was not acquired by Runner of type hosted even after multiple attempts" | 13 | CI only, all `macos-latest` (macos-26-arm64) |
| "Canceling since a higher priority waiting request ... exists" (our `cancel-in-progress`) | ~210 | every workflow, every OS |
| nothing: the run was cancelled before the matrix expanded, or before the job was queued | 28 | troupe CI and mutation-pr, infra tofu |

The never-started jobs went from queueing to cancelled in 15 to 112 minutes, so this isn't our `timeout-minutes`
(which counts only once a job runs). The legs aren't required checks. Their aggregates are (`guard tests` here, `check` in
troupe), and those fail on a `cancelled` leg. In the merge queue, a failed required check removes the pull request.

Probes in `troupe-run/infra-probe-rerun-capacity`, made and deleted 2026-12-02:
- `workflow_run` with `workflows: ["*"]` fired for every other workflow (Alpha, Beta, Gamma). It didn't fire for its
  own completed runs.
- `GITHUB_TOKEN` with `actions: write` could call `POST .../runs/{id}/rerun-failed-jobs`. The re-run attempt's
  completion fired `workflow_run` again, with `run_attempt` 2.
- `workflow_run` fires for `merge_group` runs (`event: merge_group`, `head_branch: gh-readonly-queue/main/pr-1-<sha>`).
  The queue removed PR #1 (`RemovedFromMergeQueueEvent`, reason `failed_checks`) when its group's check failed. Two
  re-runs of that merge_group run (attempts 2 and 3) were accepted, and the pull request stayed out of the queue
  through both. A cap at attempt 3 stopped there.

## Goals / Non-Goals

**Goals:**
- One definition of "never started", in one delivered file, used by both the re-run and the aggregates.
- No one has to act on a never-started job in a pull request's or main's run.
- A queue drop for capacity says so on the pull request, with the re-queue command.

**Non-Goals:**
- Getting more macOS capacity, or changing any matrix: the owner chose a central fix over OS-specific ones.
- Re-queuing a pull request automatically (owner, 2026-12-02: no App enqueues).
- Retrying a job that ran and failed, flaked or timed out. Those are test results.
- troupe's own `check` aggregate: a troupe follow-up (below).

## Decisions

### D1: Never-started needs GitHub's annotation, not just a missing runner
A job is never-started when it's `cancelled`, `runner_id` is 0 or null, `steps` is empty, **and** one of its check
run's annotations contains "was not acquired by Runner". The first three alone match about 240 ordinary
cancellations for every 13 real ones (table above), and re-running those would re-run superseded work, and on main
cancel a newer run (`ci-main-runs-cancel-each-other`).

Alternative: runner and steps only. Rejected for that reason.

The match is on the stable middle of the sentence, not the whole line, which starts "The job" and ends "after
multiple attempts". If GitHub rewords the annotation, the result is safe: nothing is re-run, and the job is reported
as cancelled, as today. An annotation read that fails counts as "no", and is said in the output.

### D2: One stdlib script, `scripts/runner_capacity.py`, with three entry points
- `classify`: the D1 rule over one attempt's jobs, a pure function over the parsed REST payloads. It returns passed,
  skipped, never-started and other-failed jobs. Every decision below is built on this, and the tests feed it real
  payloads copied from runs 46762302993, 46865431013 and a superseded run.
- `rerun`: run by the workflow (D3). It reads the run and its attempt's jobs and annotations, decides (D4), and
  either re-runs, comments (D5), or does nothing. It writes the decision to `$GITHUB_STEP_SUMMARY`.
- `legs`: run by an aggregate (D6). It reads the aggregate's own run and attempt, and prints one line per
  never-started job.

It reads GitHub through `gh api` with the job's `GITHUB_TOKEN`, as `queue_passed.py` does. It's standard library
only, as every delivered script is, and type-checks for Windows (guard-delivery). One file, so the definition lives
in one place. Alternative: a subcommand of `guard.py`. Rejected: guard.py is already 5,400 lines, and gate-files D8
split `quality_audit.py` out for the same reason.

### D3: One delivered workflow, `rerun-capacity.yml`, on `workflow_run: ["*"]`
`on: workflow_run: {workflows: ["*"], types: [completed]}`, with a job-level `if:` that skips a run whose
conclusion is `success` or `skipped`, and the workflow's own runs (`github.event.workflow_run.name !=
github.workflow`). The probe showed it doesn't fire for itself, and the `if:` makes that explicit. `workflow_run`
runs the default branch's copy, so a pull request can't change what it does. It checks out the default branch only,
for the script, and reads nothing from the judged run except ids through the API. Permissions are
`actions: write` (re-run) and `pull-requests: write` (D5) on the one job, and `checks: read` for annotations.

Alternatives:
- Listing workflow names: each repository's list would differ, and a new workflow would be missed. Rejected, since
  `"*"` is probed.
- An org webhook, or an App reacting to `workflow_job`: needs a server we don't run. Rejected.
- A schedule that sweeps runs: crons run late here (`drift-schedule-runs-late`). Rejected.

### D4: When a run is re-run
All of these must hold:
1. The run's event isn't `merge_group` (D5).
2. At least one job in the attempt never started, and every other job that didn't pass or skip is a **follower**:
   a job that ran, failed, and has an annotation carrying "no runner (GitHub capacity), not a test failure", which
   only D6's `legs` step writes. The recorded runs show why this is needed. In infra 46762302993 and troupe
   46865431013, the aggregate (`guard tests`, `check`) also failed, with a runner, because of the lost leg. The jobs
   API doesn't expose `needs`, so the aggregate's own annotation is what shows it failed for that leg, and not for
   a reason of its own. An aggregate without the `legs` step (troupe's `check`, until its follow-up) therefore
   blocks the re-run: it fails safe.
3. `run_attempt` < 3. That gives 3 attempts in all (owner, 2026-12-02).
4. No newer run of the same workflow exists for the same `head_branch` and `event`
   (`GET .../workflows/{id}/runs?branch=&event=`, comparing `run_number`). So a superseded pull request run isn't
   re-run, and main's newest CI run is never cancelled by re-running an older one in the same concurrency group.

The action is `POST .../runs/{id}/rerun-failed-jobs`. It re-runs the failed and cancelled jobs and the jobs that
depend on them, so the aggregate reports again. The re-run's completion fires D3 again, with the attempt
incremented. The summary always says which condition decided.

### D5: A merge-queue drop gets one comment, and no re-queue
For a `merge_group` run where condition 2 holds, the pull request number comes from `head_branch`
(`gh-readonly-queue/<base>/pr-<n>-<sha>`). It gets a comment saying it was "Dropped from the merge queue for runner
capacity, not a test failure", naming the jobs, linking the run, and giving "Re-queue with
`gh pr merge <n> -R <repo> --auto --rebase`". There's one comment per run: the
run isn't re-run, so D3 fires for it once. If the branch name doesn't parse, nothing is posted and the summary says
why. Nothing enqueues. In the guard, enqueuing is the owner's (`owner-only`), and the owner declined an App doing it.

### D6: Aggregates call `legs` before deciding, and still fail
- `guard tests` (ci.yml): a step before "The legs' result" runs `runner_capacity.py legs` when `needs.guard-tests.
  result` isn't `success` or `skipped`. `guard_tests_needed.py --result` keeps deciding pass or fail. For
  `cancelled`, its message points at the capacity lines, rather than at "each leg's own check", which has nothing
  for a leg that never ran.
- `claude review completed` (claude-review.yml): the same step, when any of its `needs` failed or was cancelled,
  read from the base commit (D8).

Each never-started job becomes an `::error::` annotation reading "<job>: no runner (GitHub capacity), not a test
failure", followed by the next step:
- "re-run automatically as attempt k+1 of 3 if nothing else failed";
- or "attempts used up: re-run by hand with `gh run rerun <id> -R <repo> --failed`";
- or, in a merge group, "the merge queue drops this entry: re-queue with `gh pr merge <n> -R <repo> --auto
  --rebase`".

`legs` always exits 0. The decision stays where it is, so a failure to read the API can't turn a red check green.
The jobs gain `actions: read` and `checks: read`.

### D7: Delivered with the guard
`scripts/runner_capacity.py` and `.github/workflows/rerun-capacity.yml` join `guard_files` in
`tofu/guard_delivery.tf`, and `guard_tests_needed.py`'s `DEPENDS_ON` (a test fails if a delivered file isn't there).
troupe then calls `legs` from its own `check` aggregate (follow-up). website has a single `test` job and needs
nothing beyond the delivered workflow.

### D8: `claude review completed` reads, from its base, and can't change its verdict
`claude review completed` was built with no token, no secret and no checkout (review-completed-check design D2 to
D4). It decides only from its `needs` results. Without D6's step it can't name a review session that never got a
runner, so D4 would never re-run such a run. The owner chose to narrow that lockdown rather than leave the review out
(2026-12-02, #454, option A). The job gains:
- `actions: read`, `checks: read` and `contents: read`, so it still can't write anything;
- one checkout, `ref: github.event.pull_request.base.sha`, sparse to `scripts/runner_capacity.py`, with no persisted
  credentials, so no code from the pull request runs in it;
- D6's `legs` step.

Both steps run only when a needed job failed or was cancelled, and both continue on error, so a base without the
script, or a failed read, leaves the verdict exactly as before. The step that decides is unchanged, and its pinned
hash still holds. `scripts/tests/test_claude_review_workflow.py` pins this narrower shape: the read-only scopes, the
base SHA as the ref, the single path, and continue-on-error. Any departure from it fails.

Alternative: leave the review out, so a never-started session needs a manual `gh run rerun --failed`. Rejected by
the owner.

## Risks / Trade-offs

- [GitHub rewords the annotation] → nothing is re-run, and jobs are reported as cancelled, as today. A test pins
  the real annotation text, so the rule's source is visible.
- [A re-run lands while capacity is still short] → it costs one more attempt, capped at 3. After that, the summary
  gives the manual command.
- [Re-running main's CI starts tofu's plan again] → that's wanted: tofu.yml's plan follows a green CI run on main.
- [`"*"` also matches Dependabot's and Pages' dynamic workflows] → they're judged by the same rule. Re-running a
  never-started job there is as right as anywhere.
- [A run Dependabot started] → GitHub gives a `workflow_run` workflow a read-only `GITHUB_TOKEN` when Dependabot
  triggered the run it follows, so `rerun-failed-jobs` would be refused, and the job would go red. The job is
  skipped when either the run's `actor` or its `triggering_actor` is `dependabot[bot]`, so such runs are re-run by
  hand, as today. Both fields are tested because a person's re-run of a Dependabot run changes only
  `triggering_actor`, and which one GitHub's token rule follows isn't probed. A skip can't change a required check,
  and with both fields tested the outcome is the same whichever one it is.
- [A merge_group run with capacity loss and a PR ahead that failed] → if any job failed for a real reason, D5 posts
  nothing. A group whose only failure is capacity was dropped for capacity.
- [Rate of API calls] → one jobs list, one runs list, and annotations only for cancelled runnerless jobs, per
  completed failed run.
- [Two attempts on the same run at once] → D3 fires once per attempt's completion, so attempts are sequential.

## Migration Plan

Merge, then the owner approves main's plan, which delivers the two files to troupe and website. The capacity rule
starts in each repository on its next completed run, with no other change. Rollback: revert the commit and apply,
and the delivery removes the files.

troupe follow-up, for the orchestrator to file in troupe-run/troupe: troupe's `check` aggregate (`scripts/
check_result.py` from ci.yml's `check` job) runs `uv run ... scripts/runner_capacity.py legs` before deciding, with
`actions: read` and `checks: read`, as D6 does for `guard tests`.

Every workflow step runs the script as main runs every delivered script since #456 (spec: python-pin):
`uv run --no-config --no-project --python 3.14`, after `astral-sh/setup-uv`. That's in `rerun-capacity.yml`,
`guard tests` and `claude review completed`.
