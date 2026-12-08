# Tasks

## 1. Fixtures from the real drop

- [x] 1.1 Copy GitHub's responses for troupe#708's drop into one tape,
  `scripts/tests/fixtures/auto_merge/troupe-708-requeue.json`, as the other auto-merge fixtures are: the pull request's
  merge-queue timeline, the runs for group head `039cc487…`, the CI run's attempt-1 jobs and the annotations of its
  unpassed jobs, the group commit's check runs, and the two compares (group base...group head, merge base...pull
  request head). Verify each is a GitHub response: its entry in that directory's `provenance.json` records how it was
  read (a `Tape` around `gh api`, as the owner's read-only login) and what was trimmed. (Reworded from a
  `requeue-708/` directory with a README, which this repository's fixtures don't use, in review.)

## 2. Finding and judging a drop (design D2, D6)

- [x] 2.1 In a new `scripts/auto_merge_requeue.py`, read the last merge-queue add and remove events and the
  force-pushes from the timeline, and pick out a drop: removed by `github-merge-queue` for `failed_checks`, with no add
  after it. Verify with tests: troupe#708's timeline is a drop; a removal by the owner, a removal for another reason,
  and a re-add after the removal aren't.
- [x] 2.2 Judge the group's runs with `runner_capacity.classify` through an adapter to the evaluator's `GitHub`
  reader: capacity-only when every run has finished, at least one job never started, and no job failed for another
  reason. Verify with tests over the #708 fixtures (capacity-only), the same with a guard job that ran and failed,
  with a run still in progress, and with annotations that can't be read.

## 3. The exact head (design D3)

- [x] 3.1 Match the pull request to the group: no force-push after the add; the two compares give the same commits
  (author email, author date, message, in order) and the same files, statuses and patches (hunk line numbers
  dropped). Verify with tests: #708 matches; a force-push after the add, an added commit, an amended commit with the
  same message and date but a changed file, a truncated or unreadable compare each don't, and the reason is named.

## 4. Cap, record and acting (design D5, D6, D8)

- [x] 4.1 The `requeue` record: one App comment per head with the marker `<!-- auto-merge:requeue <head> -->`, listing
  each group head acted on and its outcome; add the kind to `auto_merge.py`'s marker pattern. Count acted-on groups;
  cap 2. Verify with tests: first re-queue (1 of 2, with the runs' links), second (2 of 2), a third drop (cap reached,
  with `gh pr merge <n> -R <repo> --auto --rebase`, nothing queued), two runs after one drop (queued once), a new head
  (counts from 0).
- [x] 4.2 Act: check open, not a draft, base main, no `hold`, no conflict; write the record, then enqueue the current
  head by its SHA; on a refusal correct the record with GitHub's words and the command, and fail the run. Follow
  `AUTO_MERGE`: dry-run records "would have re-queued" and queues nothing. Verify with tests over the replay: the exact
  writes and mutation for on, dry-run, refused, held and draft.
- [x] 4.3 Call it from `act()` for a pull request that isn't in the queue, before the safe-PR rule, for an owner-queued
  and an App-queued drop alike. Verify with `test_auto_merge.py` additions: an App-queued #708-shaped drop is
  re-queued (not "re-queueing it is the owner's"), and a pull request with no drop is judged as before.

## 5. `runner_capacity.py` wording (design D7)

- [x] 5.1 Change the merge-queue comment and the merge-group next step to say auto-merge re-queues it, the same head
  up to its limit (the number lives only in `auto_merge_requeue.CAP`, design D7), with the command for when it says it
  didn't. Verify with `test_runner_capacity.py`'s updated expectations
  for the #608 scenario and the merge-group leg.

## 6. Docs, bar and delivery

- [x] 6.1 `docs/pull-requests.md` ("What stops it", once per head; "What you see": the re-queue comment) and
  `docs/development-workflow.md` ("The merge queue isn't re-run"): a capacity-only drop is re-queued automatically,
  the exact head only, at most twice per head, whoever queued it. Verify `test_guard_docs.py` passes.
- [x] 6.2 Run `uv run scripts/check.py` on the finished branch (size, complexity, mypy, ruff, tests) and record the
  result here.
  Result (2026-12-08, before the archive): `uv run scripts/check.py` passed every gate: ruff, mypy --strict and its
  win32 run of the delivered files, complexity, size ("no added or grown file above 49,152 bytes";
  `docs/development-workflow.md` at 99,264 of its 99,328 cap), 4831 tests passed and 25 skipped, tofu fmt, init and
  validate. tflint isn't installed here, so CI runs it. `test_auto_merge_requeue.py`'s tests (41 then; 50
  collected at the final head, 47 functions with one parametrized four ways) also failed, as they should, against each of seven hand mutations of the module (cap 3, no force-push check, no actor check, raw hunk
  headers, a group judged without its other jobs, a group acted on twice, `hold` ignored). Recorded against GitHub on
  the night's three drops, the module finds each one capacity-only and its head the one that was queued: troupe#708,
  troupe#711 and infrastructure#529.

## Workflow follow-up

- The plan delivers `scripts/runner_capacity.py` to troupe, website and claude-plugins, every target in
  `guard_targets`. Once #533 has merged and applied and this branch is rebased onto that `main`, the owner runs
  `uv run scripts/tofu.py plan` in this worktree. Verify it shows one change to that file in each of the three and
  nothing else, and quote its summary line in a comment on the pull request. This was tracked task 6.3, moved here
  because the plan runs only after the archive, as the last step before the pull request is marked ready
  (coordinator, 2026-12-08).
- Archive on the branch before the plan reaches the owner; push nothing after the owner approves it.
- After the merge: comment on #537 with the PR and the archived change; check it's closed and its card is Done.
