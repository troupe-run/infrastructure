# runner-capacity fixtures

These payloads were read from GitHub's API on 2026-12-02 (rerun-never-started-jobs, task 1.1), for
`scripts/tests/test_runner_capacity.py`. Each one is cut down to the fields `scripts/runner_capacity.py` reads. A test
that needs another value (a later attempt, another event, a real failure) changes that one field, so every shape is
GitHub's own.

Each run was read with the command below. `created_at` and `updated_at` were added on 2026-12-24
(pace-capacity-retries, task 1.1), read the same way:

```
gh api repos/troupe-run/<repo>/actions/runs/<id> \
  --jq '{id,name,event,status,conclusion,run_attempt,run_number,workflow_id,head_branch,html_url,created_at,updated_at}'
```

Its first attempt's jobs were read with:

```
gh api "repos/troupe-run/<repo>/actions/runs/<id>/attempts/1/jobs?per_page=100" \
  --jq '{total_count,jobs:[.jobs[]|{id,name,status,conclusion,runner_id,runner_name,labels,steps:[(.steps // [])[]|{name,conclusion}]}]}'
```

Each `<repo>-annotations-<job id>.json` file was read with:

```
gh api repos/troupe-run/<repo>/check-runs/<job id>/annotations --jq '[.[]|{annotation_level,message}]'
```

| Run | What it shows |
|---|---|
| `infrastructure-46762302993` | infra#453's merge-queue run. `guard tests (macos-latest, Python 3.13)` never got a runner (job 143053795588: "not acquired by Runner"), and `guard tests` failed for it (143062860489) |
| `troupe-46865431013` | troupe#608's merge-queue run (`gh-readonly-queue/main/pr-608-…`). `check (macos-latest, Python 3.14)` never got a runner (143405431483), and `check` failed for it (143426897481) |
| `infrastructure-44533777339` | a pull request run superseded by a newer push. Its macOS legs were cancelled with no runner, but carry "Canceling since a higher priority waiting request" (135593999561 and others). The Windows legs were cancelled after getting a runner |
| `troupe-50935861235` | troupe#889's merge-queue run, read on 2026-12-22 (know-abandoned-legs, task 1.1). `check (macos-latest, Python 3.15)` never got a runner (157239459247), and `check` failed for it (157250631677) after GitHub gave it the legs' result `abandoned`. The leg's own job is `cancelled`, as in any other no-runner run |
| `troupe-51329846292` | troupe#908's pull request run, read on 2026-12-24 (pace-capacity-retries, task 2.1), for the sweep's tests. Its jobs are attempt 3's, read with `attempts/3/jobs`, and the run is as it stood after attempt 3: `run_attempt` 3 and `updated_at` 13:14:18, attempt 3's own, in place of attempt 5's. It adds `path`, `head_sha` and `head_repository.owner.login`, which the sweep reads. `check (macos-latest, Python 3.15)` never got a runner (158601960978), and `check` failed naming it (158612018834) |
| `troupe-45962557872` | a push to main cancelled before its matrix expanded. `check (${{ matrix.os }}, …)` has no runner, no steps and no annotations (140383576014). `what does it need?` was cancelled by a newer run (140383557152) |

The annotation of the job that never started reads, in full: "The job was not acquired by Runner of type hosted even
after multiple attempts".

`rerun-already-running.stderr` is what `gh` printed to stderr, exiting 1, for the second of two
`gh api -X POST repos/troupe-run/infra-probe-check-suite/actions/runs/51574177469/rerun-failed-jobs` calls a second
apart, on 2026-12-24 (event-driven-backstops, task 1.1). The first was answered `201 Created`; the second
`403 Forbidden`, with the body `{"message":"This workflow is already running", ...}`. Two sweeps can make exactly
that pair of calls when two completions start them seconds apart.
