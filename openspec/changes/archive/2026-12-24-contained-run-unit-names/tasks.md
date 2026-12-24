# Tasks

## 1. The containment tests in a file of their own

- [x] 1.1 Move the containment section of `scripts/tests/test_mutation_workflows.py` (`RUNS` through the
  kill-own-group test, with `STATE_OF`, `ORPHAN` and their helpers) unchanged to
  `scripts/tests/test_mutation_containment.py`, importing what it shares from the original, with the same pytest
  markers (design D5). Verify: `uv run pytest scripts/tests/test_mutation_workflows.py
  scripts/tests/test_mutation_containment.py -q` collects the same number of tests as before the move, all passing or
  skipping as before, and both files are under 49,152 bytes.

## 2. The verdict comes from the run's own evidence

- [x] 2.1 Add `scope_ran_out_of_memory` to the containment block in both workflows: journal text on stdin, a field
  equal to the scope's full name, and `oom` (design D3). Tests on every OS, with journal text: the kernel's real
  `oom-kill:` line for the scope matches; the same line for a scope whose name begins with this one's
  (`…-612` vs `…-6129`) doesn't; a line naming the scope without `oom` doesn't; a name with pattern characters in its
  job part matches only itself. Verify: those tests pass, and fail against the old `grep -F` check.
- [x] 2.2 Name the unit with a UUID from `/proc/sys/kernel/random/uuid` and collect it when it ends
  (`-p CollectMode=inactive-or-failed`) (design D1, D2). Tests: the block's shape names both; a contained test runs the
  out-of-memory command and then a second run in the same job (same `GITHUB_RUN_ID` and `GITHUB_JOB`), and the second
  starts and exits 0, with a unit name different from the first's. Verify: the portable tests pass here, and fail
  against the old block; the contained ones run on the ready head's Linux check leg (Workflow follow-up).
- [x] 2.3 Record that the run started, capture stderr through `tee`, and report a run that never started as that, with
  its reason, before any out-of-memory, signal or status message (design D4). Tests on every OS, with a stand-in
  `sudo` on the PATH: a `systemd-run` that prints `Failed to start transient scope unit: Unit <u>.scope was already
  loaded …` and exits 1, while `journalctl` returns out-of-memory lines naming that same unit, gives
  `::error::the mutation run never started: Failed to start transient scope unit: …`, status 1, and no "ran out of
  memory"; a start failure with nothing on stderr says so. Existing contained tests (stdin and SIGINT kept, status
  passes through, signal, out of memory, kill -1, own group) still pass. Verify: the portable tests pass here, and fail
  against the old block; the contained ones run on the ready head's Linux check leg (Workflow follow-up).
- [x] 2.4 Update `docs/mutation-testing.md`'s paragraph on how the step reports a run's end: never started, then out of
  memory (its own scope's lines only), signal, status; and that each run's scope is unique and collected. Verify: the
  doc names the four messages as the block prints them.

## 3. Checks

- [x] 3.1 `uv run scripts/check.py` passes in full (with the slot from the coordinator), including the size gate for
  both test files. Verify: its output ends clean.

## Workflow follow-up

- Draft PR closing #659; act on Claude's review; archive into the last commit; mark ready.
- The contained tests' result on the ready head's `check` leg (Linux) is the evidence for 2.2 and 2.3's contained
  parts. The owner's plan approval waits for it green (coordinator, 2026-12-24); a contained failure is fixed and
  pushed before any approval.
- After merge: comment on #659 with the PR and the archived change; `mutation-pr.yml` reaches the listed repositories
  with the next delivery plan.
