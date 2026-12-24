# What the review reads

This is the part of the development workflow that says how Claude's review splits a pull request's reading across
sessions, what `claude review completed` judges, and what to do when it fails for what was read. The rest of the
review, and the guard's rules, are in [development-workflow.md](development-workflow.md#claudes-review).

**A large pull request's reading is split across sessions** (review-splits-large-prs design D1 to D10). The source and
test files are split into parts of at most 100 Reads, about what one session reliably reads, up to three parts, and each
part is read by its own session, all at once. Past 300 Reads the parts grow rather than add sessions, which bounds what
one run spends. The first session, the lead, also reads the prose and does the checks of the whole pull request. When
the code needs more than one part, the lead holds none of it, and up to three parts after it hold all of it: on
troupe#865 and #908 the lead gave up its code after about 20 turns in every attempt (owner, 2026-12-24, #633).

**A session that stops early keeps reading in its own job** (review-keeps-reading design D2, D3). After Claude's pass,
the job measures what it read. If source or test files on its list aren't read in full, it starts another pass over
only those, with the pull request's copies of the paths the action restores from the base put back first. A session
gets at most two more passes, and the third only if the second read something new. Unread prose never starts a pass.
The passes' reads count together, and their summaries make the session's one summary. Each pass has its own token and
reads the review conversations again first. An unsplit review's lead stays the lead on a later pass: it gets its unread
prose back too, and does its other checks again.

Once the sessions finish, the run works out what they read together, from the action's record of each session's tool
calls, never from what Claude says. Any source or test file that wasn't read in full goes to a follow-up session, and
what that leaves to a second follow-up; there's no third. Each session posts its findings inline, and the review's one
summary comment, from its report job, holds every session's summary and what was read. So several `claude review
(...)` jobs in a run are one review. The run's summary shows a table of each file, its kind, and whether it was read in
full, in part or not at all.

`claude review completed` fails when, after the follow-ups, a changed source or test file wasn't read in full, naming
each, or when what was read couldn't be measured. Prose that wasn't read in full is named in a warning on the check,
which still passes. A pull request that changes no source or test file passes once its review completes. So when the
check passes, the review of the head finished, and its sessions together read every changed source and test file in
full. It doesn't mean the code has no bugs, that the review checked the callers of what changed, that it read the
prose or the data, that the lead checked the tasks, the issue, the commits and the guides (nothing measures those), or
that the owner's review can be skipped. The prompt asks the review to search for and read the
uses of each changed name, and the run's summary lists the searches it made and the unchanged files it read, but
that's reported, not required. Each session's summary names the files on its list that it says it didn't read in full.
That's Claude's own account; the check's warning and the table are what was measured. When the check passes with a
warning, it has passed: act on the findings as usual, and mark the pull request ready once nothing is open. The
warning stays on the run for the owner to see. When the check fails for coverage, the pull request hasn't been
reviewed: don't mark it ready. Re-run the run it names (`gh run rerun <id>`, which the message gives filled in), or
ask the owner. **A re-run reads only what's left** (review-keeps-reading design D4). Re-run the whole run: `--failed`
repeats only the check, which judges the same reads. A whole re-run repeats every job, but each attempt saves what its
sessions read so far in the actions cache, under the run, the attempt and the job. The re-run's plan restores the
newest entry and accepts it only if it names the same merge commit and the same list of changed files. Then the lead
runs again for its checks, and the parts get only the source and test files still not read in full. Each re-run can
only add to what was read. A new push is a new run, which restores nothing and reads everything. The owner may review
it by hand and merge it past the failed check with
`gh pr merge <n> -R troupe-run/<repo> --rebase --admin`, which the check's message gives filled in (README, "The
owner's bypass works only on pull requests"). That's the owner's alone: the guard refuses it to an agent
(`owner-only`), and an armed auto-merge stays BLOCKED on the failed check until then. Nothing carries between runs,
only between attempts of one run: each new run reads all of the code again (owner, 2026-12-17, on #280).
