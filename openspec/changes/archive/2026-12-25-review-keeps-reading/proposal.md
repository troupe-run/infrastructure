# Proposal

## Why

On a large pull request, `claude review completed` fails for coverage because the review's sessions stop of their own
accord before reading their lists, not because they run out of turns. The documented recovery, a re-run, starts the
whole review again from nothing, so it fails the same way (#633). The job logs of troupe#865 (run 50705420091,
attempts 1 to 4) and troupe#908 (run 51509179959, attempts 1 and 2) show this:

- **The lead stops first.** In all six attempts, round 1's part 1 ended "success" after about 30 seconds and 13 to 20
  turns, against a cap of 320 to 400. It had read 0 to 2 of the 63 to 128 files on its list. Its summary on #908 says
  "This was a partial read: a lead review of 3 sessions ... and I didn't cover everything." The lead also carries the
  prose and checks 2 to 5, and it gives up its share of the code.
- **Follow-ups sometimes stop too.** On #865 attempt 4, follow-up 1 read 1 of its 42 files in 17 turns. After the
  second follow-up round there's no third, so what's left fails the check.
- **A re-run repeats every job.** The issue says a re-run repeated only the follow-ups. In fact, each attempt's jobs
  list shows the plan, every part and every follow-up running again, and the earlier attempt's artifacts are replaced.
  So each re-run is a fresh try with the same sessions, and nothing it read before counts.

## What Changes

- **A session keeps reading in its own job** (owner, 2026-12-24, Q1 A). After Claude's pass, the job measures what it
  read. If source or test files on its list aren't read in full, the job starts another pass over just those files.
  That pass gets the same prompt, with `session.json` rewritten to role `follow-up`. A session gets at most two more
  passes, and stops after the second pass if that pass read nothing new. The follow-up rounds stay as they are.
- **When the review is split, the lead reads no source or test files** (owner, 2026-12-24, Q1 A, refined by Q3 A).
  When a pull request's source and test files need more than one part, the lead does checks 2 to 5 and reads the
  prose, and the parts get all the code. Up to three parts hold the code, so there are up to four sessions. A pull
  request whose code fits one part keeps one session that does everything, as today.
- **A re-run reads only what the earlier attempts left** (owner, 2026-12-24, Q2 A).
  - **Saving:** each job that gathers what the sessions read (the follow-up planners and the report job) saves that
    union to `actions/cache`. The key names the run, the attempt and the job, so the entry stays in the pull
    request's own ref scope.
  - **Restoring:** on a re-run, the plan job restores the newest entry. It accepts the entry only if it names this
    run's merge SHA and this attempt's digest of the file list.
  - **Planning:** the plan gives the parts only the source and test files still not read in full. The lead always
    runs again. Each re-run can only add coverage.
- The coverage failure's message says that a re-run reads only what's left. `docs/development-workflow.md`'s "A large
  pull request's reading is split across sessions" moves to its own page, so the guide stays under its size ceiling,
  and that page says what a re-run repeats.
- To keep `.github/workflows/claude-review.yml` under its `[size.allow]` ceiling, the report job's "Gather what the
  sessions read" becomes an alias of the follow-up planners' identical script. The ceiling isn't raised.

## Capabilities

### New Capabilities

- `pr-review-reading`, split from `pr-review` at the archive so that `pr-review` stays under its size ceiling:
  - When the review is split, the first part holds the prose and the whole-pull-request checks and no source or test
    files.
  - A session that stops early keeps reading in its own job, each later pass with its own token.
  - A re-run reads only what earlier attempts of the same run left unread.

### Modified Capabilities

- `pr-review`:
  - The split into parts counts code parts after the lead.
  - The coverage failure's message names the re-run as the route that reads what's left.

## Impact

- `.github/workflows/claude-review.yml`:
  - the plan job's packing and its cache restore;
  - the session job's passes;
  - the gather script's saved union;
  - the report job's alias;
  - the completed job's message.

  The file is delivered, so this reaches troupe, website and claude-plugins (`guard_targets`) by a delivery the owner
  approves, after each target's delivery preview passes.
- New tests in new files (`scripts/tests/test_claude_review_keeps_reading.py`,
  `scripts/tests/test_claude_review_rerun.py`), plus the pinned hashes and step lists in
  `scripts/tests/test_claude_review_workflow.py`.
- Docs: `docs/development-workflow.md` and a new page for the review's reading, plus `openspec/specs/pr-review` and
  the new `openspec/specs/pr-review-reading`.
- No new secret, token or permission. The cache is written only by our own steps, in jobs that don't check out the
  pull request. Forks' and bots' pull requests are still skipped and get no secrets. The environment approval on pull
  request plans is untouched.
- OpenTofu: no resource changes in infrastructure's plan. The delivery after the merge is the owner's to approve.
- Out of scope: #634 (the mutation run's budget report, a separate issue, owner 2026-12-24), and #666 (`AGENTS.md`
  missing from `RESTORED`, filed separately).
