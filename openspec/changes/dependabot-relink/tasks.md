# Tasks

## 1. The real shape

- [x] 1.1 Record website#168 (title, branch, user, state, timestamps, description) and website#172 (title, body with
  its marker, user, labels, state, state_reason, closed_at) as `gh api` returned them on 2026-12-04, in
  `scripts/tests/fixtures/dependabot-issues/` (`pull-website-168.json`, `issue-website-172.json`), with README rows saying where they came from (design Context).
  Verify the fixture's #172 marker has no versions, and #168's title is 0.43.1 → 0.43.2 with no `Closes` line.
- [x] 1.2 Add tests to `scripts/tests/test_dependabot_issues.py` that run `plan()` on the fixture. #168 gets an `open`
  naming #172 as the issue it follows. Then, with #168 carrying `Closes #<new>` and the new issue open, nothing is
  planned. The same fixture with #168's title back at 0.42.11 → 0.43.1 plans nothing (the takeover case).
  Verify they fail on main's `dependabot_issues.py` (main plans nothing for the reuse).

## 2. The planner

- [x] 2.1 Markers record `old` and `new`. `read_marker()` reads them, refuses a non-string one, and falls back to the
  issue's title for a marker without them (design D2).
  Verify tests: a new marker round-trips, a malformed `new` is a `ReadError`, and #172's marker plus title read as
  0.42.11 → 0.43.1.
- [x] 2.2 `plan()` takes the newest App issue naming a pull request (D4). For one closed as completed, it compares the
  pull request's `(old, new)` with the issue's: equal is left alone, different plans `open` with `follows`, and
  unreadable is reported in `unreadable` with nothing opened (D3, D5).
  Verify the 1.2 tests pass, plus a test for the unreadable case. Existing `test_dependabot_issues.py` tests pass
  unchanged, apart from any that pin the marker's text.
- [x] 2.3 `act()` opens the issue as any open does, then comments on the completed issue and the new one, each naming
  the other. `describe()` says it follows the old issue. `misses()` counts it as event work (D1, D5).
  Verify a test with a recording `gh` that checks the writes in order (POST issue, PATCH pull body with
  `Closes #<new>`, the two comments), and that the completed issue gets no PATCH.
- [x] 2.4 Update the module docstring and the issue body text that says when an issue is relinked, so they name the
  reuse case.
  Verify `uv run scripts/check.py` passes (ruff, mypy --strict, tests).

- [x] 2.5 Split `dependabot_github.py` (gh reads and writes) and `dependabot_tracking.py` (the missed-event
  tracking issue) out of `dependabot_issues.py`, unchanged, so it stays under the size gate (design D6).
  Verify `uv run scripts/check.py` passes (size, complexity, mypy, every dependabot and auto-merge test).

## 3. Live

- [x] 3.1 Run `uv run scripts/dependabot_issues.py` locally (read-only outside Actions) against the live org.
  Verify it prints "would open the issue … for #168 … following #172" for website if #168 is still open, and nothing
  else new.

## Workflow follow-up

- Record the owner's decision (D1) on #471.
- Archive the change on the branch before merging.
- After the merge: the next `dependabot-issues` run opens website#168's new issue and adds its line, or, if #168 has
  closed by then, wait for the next occurrence. Record it on #471.
