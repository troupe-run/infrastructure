# Tasks

## 1. The commit check trusts only a checked HEAD

- [ ] 1.1 Write tests first, in `scripts/tests/`, one per scenario of "The commit check scopes by staged paths only
  from a checked HEAD", plus: a skipped check records its tree; the record is trimmed past 1,000 lines; a malformed
  line is ignored rather than trusted; no HEAD runs the full check. Run them and watch them fail.
- [ ] 1.2 In `scripts/guard.py`, have `commit_checks` read and write `guard-checked-trees` in the git common dir and
  trust HEAD as design D2 and D3 say, announcing why when it falls back to the full check. The tests from 1.1 pass,
  and the existing commit-check tests pass unchanged.
- [ ] 1.3 Change the SessionStart hint to the new order (design D1), and update any test pinning its text.

## 2. CI scopes an OpenSpec-only push by what it changed

- [ ] 2.1 Write `scripts/tests/test_ci_paths.py` first, against real git repositories in temporary directories and
  a stubbed API reader, one test per scenario of "A ready pull request's OpenSpec-only push runs only what that push
  changed", plus: a draft's run (job skipped) doesn't count; an unreachable `before` that can't be fetched; an API
  timeout; an empty diff; a move from outside `openspec/` into it. Watch them fail.
- [ ] 2.2 Write `scripts/ci_paths.py` (standard library, delivered-file header, design D4). The tests from 2.1 pass,
  and it passes mypy `--strict` for Windows like the other delivered scripts.
- [ ] 2.3 Wire it into `.github/workflows/ci.yml`'s `paths` step (design D5), and update the workflow's header
  comment. Any test that reads ci.yml passes.
- [ ] 2.4 Add `scripts/ci_paths.py` to `guard_files` in `tofu/guard_delivery.tf` and to `DEPENDS_ON` in
  `scripts/guard_tests_needed.py`. The test that every delivered file is covered passes, and `tofu fmt` and
  `tofu validate` are clean.

## 3. The workflow says where the archive goes

- [ ] 3.1 Update `docs/development-workflow.md` ("Claude's review"; and the archive and amend steps), CLAUDE.md
  steps 5 and 6, `openspec/config.yaml`'s "Before archiving" bullet, and README's "Ask for one plan approval" to say
  design D1's order. Also document the checked-tree record next to the `commit-checks` description, and
  `ci_paths.py` next to CI's path scoping. The docs size gate passes.
- [x] 3.2 Send the coordinator the worker and orchestrator skill lines that say to archive separately
  (`~/.claude-troupe/skills/worker/SKILL.md` lines 57 and 59; none in the orchestrator skill), for it to edit.
  Done 2026-12-16 in the plan message.

## 4. Follow-ups and coordination

- [x] 4.1 File the troupe `ci.yml` and website `ci.yml` follow-up issues with `--project "troupe roadmap"`, check
  each card is Todo, and mention them from #592.
  Done 2026-12-16: troupe-run/troupe#827 and troupe-run/website#233, both Todo; mentioned in #592's comment.
- [x] 4.2 Note on #591 and #593 which guard.py functions this change touches.
  Done 2026-12-16: `commit_checks` and its new helpers, and the SessionStart hint (comments on #591 and #593).

## 5. Evidence and review

- [ ] 5.1 The full check (`uv run scripts/check.py`, size gates included) passes, run with the infrastructure slot.
- [ ] 5.2 A plan (`uv run scripts/tofu.py plan`, run by the owner in this worktree) shows the changed
  `scripts/guard.py` and the new `scripts/ci_paths.py` once per target in `guard_targets` (troupe, website,
  claude-plugins), and nothing else.
- [ ] 5.3 Act on Claude's review of the last push by its tier, before the archive: fix or answer each must-fix and
  nit, resolve only nits, and raise decisions and disputed must-fixes with the coordinator.

## Workflow follow-up

- Archive by amending the last implementation commit, following the new rule (design D1). If the guard as delivered
  refuses that, archive in a separate commit this once and say so.
- After the merge, comment on #592 with the PR and the archived change, and check the follow-up issues are still
  open and Todo.
