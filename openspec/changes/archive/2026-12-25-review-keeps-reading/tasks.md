# Tasks

## 1. Make room

- [x] 1.1 Replace the report job's "Gather what the sessions read" script with an alias of the follow-up planners'
  (`run: &gather` / `run: *gather`), and move docs/development-workflow.md's "A large pull request's reading is split
  across sessions" and its coverage paragraph to `docs/review-reading.md`, leaving a link (design D5). Verify with
  `uv run pytest scripts/tests/test_claude_review_workflow.py scripts/tests/test_guard_docs.py`: no other change, the
  same pinned hashes, and both files smaller.
  Done: the alias cut the workflow from 130,451 to 118,478 bytes, the hashes stayed, and the docs test now reads
  `docs/review-reading.md` too (development-workflow.md 74,681 to 72,041 bytes, its ceiling lowered to 72,704).

## 2. The lead gives up its code when the review is split

- [x] 2.1 Add tests that fail first, in `scripts/tests/test_claude_review_keeps_reading.py`, running the plan step's
  script (design D1):
  - code needing 8 Reads plus prose gives one part holding both;
  - code needing 250 Reads plus prose gives part 1 with the prose only, and parts 2 to 4 with the code;
  - code needing 600 Reads gives a lead and three larger parts;
  - prose only gives one part.

  Verify that they fail on exactly these cases.
  Done: against main's workflow the three split cases fail and the small case passes.
- [x] 2.2 Change the plan step's packing and part numbering, and the prompt's lead role text. Update the pinned hash
  and any scenario in `test_claude_review_workflow.py` that assumed part 1 holds code on a split review. Verify that
  2.1's tests and `test_claude_review_workflow.py` pass.
  Done: `test_claude_review_*.py` passed (613), with the plan's hash updated and the old file's three split tests
  moved to the new file.

## 3. Keep-reading passes

- [x] 3.1 Add tests that fail first, in the same new file, running the scripts (design D2, D3):
  - "Choose what's left to read" on a record that left 2 of 5 listed source files gives `more=true` and a role
    `follow-up` `session.json` holding the 2. On a full record, or one that left only prose, it gives `more=false`.
  - It gives `more=false` for pass 3 when pass 2 added no listed source or test line.
  - Two measure runs merge into one record: the union of lines, appended searches, `measured` if either pass was, and
    `success` if either succeeded.
  - Two keep-answer runs merge the summaries under pass headings, and concatenate `resolve` and `retier`.
  - On a git repository where the merge commit changes `CLAUDE.md`, adds `.mcp.json` and deletes `.ripgreprc`, and
    the base's copies are in place, the put-back gives the commit's state: the pull request's `CLAUDE.md` and
    `.mcp.json`, and no `.ripgreprc`.

  Verify that they fail.
  Done: against main's workflow 12 of the 13 tests in the file fail; the one that passes is the unsplit case.
- [x] 3.2 Add the steps: the choose step, passes 2 and 3 (an aliased `with:`, a step `if:` and a step timeout), the
  aliased denial and measure steps, and the merging keep-answer step. Raise the job timeout to 100 minutes. Update
  `test_claude_review_workflow.py`'s step lists and hashes, moving tests to the new file where the old one would pass
  its ceiling. Verify that 3.1's tests and the review workflow tests pass, and that `uv run scripts/check.py --only
  size` reports no file over its limit.
  Done: the session jobs now have 27 steps each (6 to set up, three passes of 6 with their own token and conversations,
  two "Choose what's left to read" steps, and the upload), checked pass by pass, and the workflow tests pass. The
  workflow is 134,782 bytes against its 136,192 ceiling, which isn't raised. `--only size` isn't a flag of check.py,
  so the full check in 5.1 runs the size gate.

## 4. A re-run reads what's left

- [x] 4.1 Add tests that fail first, in `scripts/tests/test_claude_review_rerun.py`, running the scripts (design D4):
  - the gather script writes `carry/read.json` with `sha`, `listed` and ranges;
  - the plan step, given that file with a matching `sha` and `listed`, leaves fully read code and prose off every
    list, and still plans the lead;
  - it ignores the file, with a notice, for a different `sha`, a different `listed`, an unlisted path, a line past a
    target's end, or malformed JSON;
  - the gather unions `carried.json`'s lines with the sessions' records;
  - the plan's `listed` doesn't change with packing.

  Verify that they fail.
  Done: against main's workflow 13 of the file's 20 tests fail; the 7 that pass check what main already does (no
  cache step runs Claude, the pin, a planted file is ignored).
- [x] 4.2 Add the plan job's `actions/cache/restore` (only on `run_attempt > 1`), and the check and packing. Write
  `listed` into `files.json`. Add the gather script's carry output and its `actions/cache/save` step, in `follow-1`,
  `follow-2` and the report job, with the key `claude-review-read-<run_id>-<run_attempt>-<job>`. Add tests that pin
  both actions to the SHA `mutation.yml` uses, that the cache steps run only in jobs that check out nothing (save) or
  run no Claude (restore), and that the permissions don't change. Verify with the new tests and the workflow tests.
  Done: `test_claude_review_rerun.py` 20 passed, and `test_claude_review_workflow.py` passed. RUNNER_TEMP unset
  reads nothing, so a `carry/read.json` planted in the checkout never counts.
- [x] 4.3 Change the completed job's coverage message to say that a re-run reads only what's still unread, update
  `test_claude_review_owner_route.py` to match, and write `docs/review-reading.md`'s account of what a re-run
  repeats (design D6). Verify with `uv run pytest scripts/tests/test_claude_review_owner_route.py
  scripts/tests/test_guard_docs.py`.
  Done: 57 passed across the keeps-reading, re-run, owner-route and docs tests.

## 5. Integration

- [x] 5.1 Run the full `uv run scripts/check.py` (with the slot) and `openspec validate review-keeps-reading
  --strict`. Both pass, and every size gate is within its limit with no `[size.allow]` change.
  Done: the full check passed in each code commit's hook (417 s, 380 s, and again for the last fixup), size gate
  included, with no ceiling raised; `openspec validate review-keeps-reading --strict` says the change is valid.
- [x] 5.2 The PR body names the expected plan: no changes in infrastructure, and a delivery of
  `.github/workflows/claude-review.yml` to troupe, website and claude-plugins after the merge. Verify with
  `grep -n "claude-review.yml" tofu/guard_delivery.tf`, which shows that the file is in `guard_files`.
  Done: the body's "Expected plan" says so, and the grep shows the file at `tofu/guard_delivery.tf:47`.

## Workflow follow-up

- Archive once the review is clean, amended into the last commit, and lease-pushed. Mark the pull request ready once
  that push's review is clean.
- After the merge: comment on #633 with the PR and the archived change, check that #633 is closed and Done, and check
  that #634 and #666 stay open.
- On the next large pull request in troupe after the delivery, read its review run's log for passes 2 and 3 and for
  any carried reads on a re-run.
