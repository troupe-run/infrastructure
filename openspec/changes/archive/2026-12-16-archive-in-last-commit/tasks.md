# Tasks

## 1. The commit check trusts only a checked HEAD

- [x] 1.1 Write tests first, in `scripts/tests/`, one per scenario of "The commit check scopes by staged paths only
  from a checked HEAD", plus: a skipped check records its tree; the record is trimmed past 1,000 lines; a malformed
  line is ignored rather than trusted; no HEAD runs the full check. Run them and watch them fail.
  Done: 14 tests in `test_guard_commit_rules.py` ("scoping only from a checked HEAD"), and two hook-level ones in
  `test_guard_git_hooks.py` (a real `git commit --amend` of the archive; a commit after a rebase). They failed on
  `guard.checked_trees_path` missing. `declared_repo` now records its set-up commit as checked, as its hook would.
- [x] 1.2 In `scripts/guard.py`, have `commit_checks` read and write `guard-checked-trees` in the git common dir and
  trust HEAD as design D2 and D3 say, announcing why when it falls back to the full check. The tests from 1.1 pass,
  and the existing commit-check tests pass unchanged.
  Done: `test_guard_commit_rules.py` and `test_guard_git_hooks.py` 181 passed, `test_guard_check_paths.py` 132
  passed; ruff and `mypy --strict scripts/guard.py` clean.
- [x] 1.3 Change the SessionStart hint to the new order (design D1), and update any test pinning its text.
  Done: no test pinned it; `test_the_context_puts_the_archive_in_the_last_commit_before_marking_ready` added,
  `test_guard_session.py` 12 passed.

## 2. CI scopes an OpenSpec-only push by what it changed

- [x] 2.1 Write `scripts/tests/test_ci_paths.py` first, against real git repositories in temporary directories and
  a stubbed API reader, one test per scenario of "A ready pull request's OpenSpec-only push runs only what that push
  changed", plus: a draft's run (job skipped) doesn't count; an unreachable `before` that can't be fetched; an API
  timeout; an empty diff; a move from outside `openspec/` into it. Watch them fail.
  Done: 18 tests. Written before the script but first run after it, so each condition was instead broken in turn
  (merge base, job conclusion, outside paths, action, empty diff): each break failed 1 to 4 tests.
- [x] 2.2 Write `scripts/ci_paths.py` (standard library, delivered-file header, design D4). The tests from 2.1 pass,
  and it passes mypy `--strict` for Windows like the other delivered scripts.
  Done: 18 passed; ruff clean; `mypy --strict` and `mypy --strict --platform win32` clean. Reads GitHub through
  `gh api`, as queue_passed.py does (design D4 updated).
- [x] 2.3 Wire it into `.github/workflows/ci.yml`'s `paths` step (design D5), and update the workflow's header
  comment. Any test that reads ci.yml passes.
  Done: `test_ci_workflow.py` now asks for `ci_paths.py` and its five inputs (three new tests for a dropped one);
  it and `test_delivery_preview_workflow.py` 63 passed.
- [x] 2.4 Add `scripts/ci_paths.py` to `guard_files` in `tofu/guard_delivery.tf` and to `DEPENDS_ON` in
  `scripts/guard_tests_needed.py`. The test that every delivered file is covered passes, and `tofu fmt` and
  `tofu validate` are clean.
  Done: `test_needs_guard_tests.py` and `test_guard_delivery.py` 48 passed (every delivered file covered);
  `tofu fmt -check -recursive` clean; `tofu validate` passed in 6080bc60's full check.

## 3. The workflow says where the archive goes

- [x] 3.1 Move development-workflow.md's "What a commit runs" section, with "A scope is a test tag", into a new
  `docs/commit-checks.md` (design D7), leaving a pointer and linking it from README's docs table. Point the doc tests
  that read the moved text at the new file. Add the checked-tree record and `ci_paths.py` there.
  Done: `docs/commit-checks.md` (11.6 KB); development-workflow.md is down to 74,953 bytes; `test_guard_docs.py`
  reads the new file for the timeout and the example declaration, plus a new test naming the record and the script.
- [x] 3.2 Say design D1's order in `docs/pull-requests.md` ("Working on a pull request"), a line in
  development-workflow.md's "Claude's review", CLAUDE.md steps 5 and 6, `openspec/config.yaml`'s "Before archiving"
  bullet, README's "Ask for one plan approval", and `org-profile/CONTRIBUTING.md` steps 4 and 5. The doc tests and
  the size gate pass, with no cap raised.
  Done: `test_guard_docs.py` and `test_org_profile.py` 58 passed; the size gate passes for every doc (guard.py's
  ceiling is a separate question to the owner).
- [x] 3.3 Send the coordinator the worker and orchestrator skill lines that say to archive separately
  (`~/.claude-troupe/skills/worker/SKILL.md` lines 57 and 59; none in the orchestrator skill), for it to edit.
  Done 2026-12-16 in the plan message.

## 4. Follow-ups and coordination

- [x] 4.1 File the troupe `ci.yml` and website `ci.yml` follow-up issues with `--project "troupe roadmap"`, check
  each card is Todo, and mention them from #592.
  Done 2026-12-16: troupe-run/troupe#827 and troupe-run/website#233, both Todo; mentioned in #592's comment.
- [x] 4.2 Note on #591 and #593 which guard.py functions this change touches.
  Done 2026-12-16: `commit_checks` and its new helpers, and the SessionStart hint (comments on #591 and #593).

## 5. Evidence and review

- [x] 5.1 The full check (`uv run scripts/check.py`, size gates included) passes, run with the infrastructure slot.
  Done: passed in the commit hook for 6080bc60 (236s) and for the review-fix amend 6d57b086 (173s). The archive amend
  runs the `openspec` scope's gates, the size gate on the synced specs included.
- [x] 5.2 The pull request's description names the plan expected: the changed `scripts/guard.py` and the new
  `scripts/ci_paths.py` once per target in `guard_targets` (troupe, website, claude-plugins), the changed
  `CONTRIBUTING.md` in troupe-run/.github, and nothing else. Reworded (owner, 2026-12-16): the owner couldn't run
  the local plan, and CI's plan comes only after the archive, so checking it is a workflow follow-up below.
  Done: #597's description, "Expected plan".
- [x] 5.3 Act on Claude's review of the last push by its tier, before the archive: fix or answer each must-fix and
  nit, resolve only nits, and raise decisions and disputed must-fixes with the coordinator.
  Done: the review of 6080bc60 raised 1 must-fix (task 2.4 unticked) and 3 nits (stale `ci-apply` names, lower the
  workflow doc's ceiling to 75,776, guard_tests_needed.py's usage example). All four were folded into 6d57b086, whose
  review resolved them and raised nothing new (`claude review completed` passed).

## Workflow follow-up

- Once the pull request is ready and the owner approves `plan (pull request)`, check that the posted plan matches 5.2's
  expected plan, and report it to the coordinator before asking for the queue.

- Archive by amending the last implementation commit, following the new rule (design D1). If the guard as delivered
  refuses that, archive in a separate commit this once and say so.
- After the merge, comment on #592 with the PR and the archived change, and check the follow-up issues are still
  open and Todo.
