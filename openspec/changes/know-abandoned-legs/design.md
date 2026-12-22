# Design

## Context

See proposal.md, "Why". Four checks read a `needs.<job>.result`. In each one, the step before calls
`runner_capacity.py legs`, which names each job that never started:

| Check | Where it judges | What it says of a value it doesn't know today |
| --- | --- | --- |
| troupe `check` | troupe `scripts/check_result.py` (troupe's own) | refuses: "isn't one of success, failure, cancelled, skipped" |
| `guard tests` | `scripts/guard_tests_needed.py --result` | fails: "the legs' result is X; each leg's own check names what went wrong" |
| `delivery preview` | `scripts/delivery_preview.py result` | fails: "the previews' result is X; each target's job names what failed" |
| `claude review completed` | inline Python in `claude-review.yml` (delivered) | fails: "Not completed: <job> (X)" |

The other expressions that read `needs.<job>.result` in the four repositories compare it with `'success'` or
`'skipped'` in an `if:`, so a new value can't change what they decide. An `abandoned` result fails both comparisons,
which is the right answer for each: the job after doesn't run, or the capacity step does. The one exception is
claude-review's two capacity steps, which run on `contains(needs.*.result, 'failure') ||
contains(needs.*.result, 'cancelled')`.

### When GitHub reports `abandoned`

GitHub's docs don't name it. The contexts reference gives `success`, `failure`, `cancelled` or `skipped` for
`needs.<job_id>.result`, and the REST job and check-run conclusions don't include it either. Every time it has been
seen, it was in a merge-queue run where one matrix leg was cancelled with GitHub's "The job was not acquired by Runner
of type hosted even after multiple attempts" annotation, and every other leg passed:

- troupe run 49677478414 (troupe#789, 2026-12-16): `check (macos-latest, Python 3.14)`.
- troupe run 50931727440 (troupe#889, 2026-12-22): `check (macos-latest, Python 3.15)` waited from 00:06:40 to
  00:21:42Z.
- troupe run 50935861235 (troupe#889, 2026-12-22): the same leg, 00:31:43 to 00:46:44Z. Job 157250631677's log has
  the `legs` step's "no runner (GitHub capacity)" line, then `LEGS: abandoned`.

In each case, the leg's job came back from the API as `cancelled` with no runner and no steps. Only the result the
dependent job saw was `abandoned`. A probe can't produce a runner shortage on demand, so these runs are the evidence.

## Goals / Non-Goals

**Goals:**
- One list of known results and one sentence per result that isn't a pass, used by every check above.
- Name `abandoned` in plain words, and keep refusing anything else, by name.

**Non-Goals:**
- Changing how a never-started job is detected or re-run. The detection reads the leg's own job, which is
  `cancelled` whatever result its dependents saw (see "What doesn't change").
- Treating `abandoned` as a pass. The leg wasn't tested.

## Decisions

### D1. The list and the sentence live in `runner_capacity.py`

`runner_capacity.py` already holds the rule for a job that never started and the "no runner (GitHub capacity)" words
the sentence points at. It's delivered to every target, and every one of these checks already runs it. So it gets
`RESULTS` (the documented four, then `abandoned`, with the runs above cited in its comment) and
`result_problem(whose, result)`. That returns the clause saying why a result that isn't a pass fails:

- `cancelled`, `abandoned`: the jobs named above as "no runner (GitHub capacity)" never got one and aren't test
  failures, and that line says what happens next (spec: runner-capacity). For `abandoned` the clause first says
  what it is: "GitHub's result when one of them never got a runner". Any other job's own check names what went
  wrong.
- `failure`: each job's own check names what went wrong.
- Empty: it was given no result.
- Anything else, `success` and `skipped` included, since a caller passes those only by mistake: the value isn't
  a result GitHub is known to report, followed by the five it knows.

`whose` is the caller's possessive ("the legs'", "the previews'"), so each check keeps its own subject.

*Alternatives:* a new delivered module just for results. That's one more file in every target's delivery, and the
words it needs are already in `runner_capacity.py`. A copy of the list in each script is the spot fix the owner ruled
out.

### D2. The two infrastructure scripts import it

`guard_tests_needed.py` and `delivery_preview.py` each keep their own `success` and `skipped` rules. They hand
every other result to `runner_capacity.result_problem`. Both run as `uv run --no-project scripts/<name>.py`, which
puts `scripts/` first on the import path. `delivery_preview.py` already imports its neighbour `tofu_text` that way.
`delivery_preview.py` also gets its own sentence for one gap: previews that report `success` while `deliveries`
answered no targets. Until now that case fell through to the generic line.

### D3. `claude review completed` keeps its script self-contained, and a test holds its words to D1's

The completed step is the one that decides the required check, and its script is pinned by hash in
`test_claude_review_workflow.py`. Only the capacity steps before it read `runner_capacity.py`, which is checked out
from the base, and they continue on error, "so neither can change what the step after them decides". Importing the
file into the deciding step would break that. So the step names an `abandoned` job as `<job> (abandoned: GitHub's
result when one of its jobs never got a runner)`. It's already refusing every value that isn't a pass, naming it.
A test reads the step's script and checks that it carries `runner_capacity`'s `ABANDONED` wording, so the words can't
drift. The two capacity steps' condition gains `|| contains(needs.*.result, 'abandoned')`.

*Alternative:* import `runner_capacity` in the completed step when the checkout left it there. That ties the decision
to a file whose checkout is allowed to fail.

### D4. What doesn't change

`runner_capacity.classify` reads each job's API conclusion, which is `cancelled` for the leg. It also reads the
aggregate's annotations, where the `legs` step's "no runner (GitHub capacity), not a test failure" line makes the
aggregate a follower. So `rerun-capacity` re-runs a pull request's run, or comments on a merge-queue run's pull
request, whether the aggregate saw `cancelled` or `abandoned`. Auto-merge's re-queue reads the same rule (spec:
auto-merge, "GitHub reports the legs abandoned"). Tests pin this with a fixture built from run 50935861235's jobs.

### D5. troupe's `check_result.py`: a troupe pull request after the apply

`check_result.py` is troupe's own file, not in `guard_files`. It judges troupe's `scope` answer, which no other
repository has, so it stays troupe's. It can use D1's list and sentence once the apply has delivered the new
`runner_capacity.py` to troupe's `main`. Until then, an import of `result_problem` would fail. The troupe change:

- `import runner_capacity` (beside it in `scripts/`). Drop its own `RESULTS`. Keep its `success` and `skipped`
  rules, and return `runner_capacity.result_problem("the legs'", legs)` for everything else, unknown values
  included.
- Its tests cover `abandoned` (the message names it as no runner, not unknown), `cancelled`, `failure`, an unknown
  value (`timed_out`, named) and an empty one.
- The pull request names run 50935861235 as the case it fixes, and this change as the source of the words.

This repository has no hook into troupe's files, so this change can't make that edit itself. The coordinator sends it
to a troupe worker, or files it as a troupe issue on the board.

## Risks / Trade-offs

- [GitHub reports `abandoned` for a cause other than no runner] → The sentence points at the jobs the `legs` step
  named. When it named none, the reader sees `abandoned` explained and no capacity line, and reads the run's jobs, as
  for `cancelled` today. The check still fails, so nothing passes that shouldn't.
- [GitHub adds yet another value] → It is refused, named, with the five known. That's the failure this issue had,
  but now with the list to add it to.
- [The delivered `runner_capacity.py` reaches troupe before troupe's `check_result.py` uses it] → Harmless: troupe
  keeps its current wording until its pull request lands.

## Migration Plan

1. This pull request merges, and the owner approves the plan. The plan shows `scripts/runner_capacity.py` and
   `.github/workflows/claude-review.yml` changing in troupe, website and claude-plugins.
2. The apply delivers both files to each target's `main`.
3. troupe's pull request (D5) moves `check_result.py` onto them.

Rollback: revert this change and re-apply. The scripts fall back to their own wording, and nothing that passed
starts failing.
