# Scheduled workflows

GitHub starts this org's scheduled runs 6 to 8 hours late. It also runs only a few of a frequent cron's slots each
day: in the week to 2026-12-24, auto-merge's 15-minute cron ran 32 of 672 (#664). So:

- **No schedule assumes a time of day.** A daily or weekly run happens, but hours after its cron. Its age limit in
  the schedule watch allows for that.
- **A sub-daily design runs on events.** auto-merge and the capacity sweep each run on the completions that can change
  what they'd do. Their crons are nets for a quiet repository. A new design that needs a sub-daily pace does the
  same.
- **The watch checks the nets.** An entry in `scripts/watched-schedules.json` may set `min_runs_per_day`. The watch
  then reports the workflow when its schedule started fewer runs than that in the last 24 hours (spec:
  schedule-watch).
- **No cron starts on the hour**, when GitHub's load peaks (`scripts/tests/test_cron_minutes.py`).

## The capacity sweep's clocks

`rerun-capacity.yml`'s sweep re-runs a run that lost a job to runner capacity, hourly for a day
([development-workflow.md](development-workflow.md#a-job-that-never-got-a-runner)). It has two clocks:

- **After every judge**, as a second step on the judge's runner. In a repository whose runs fail or are cancelled,
  these completions keep the pace, and they ask for no runner of their own. Two sweeps started seconds apart may
  find the same run due. GitHub then refuses the second re-run as already running, which the sweep notes and
  doesn't count as a failure.
- **On an hourly schedule**, for a quiet repository.

A Dependabot run's completion starts no judge, so in a quiet repository its re-runs wait for the schedule (#668).

## auto-merge's net

auto-merge runs when a CI, guard, review or hold-label run completes, or DCO's check suite completes, in any of the
four repositories ([pull-requests.md](pull-requests.md#auto-merge)). Its 15-minute cron is the net for what starts no
workflow: a person resolving the last conversation (#667).
