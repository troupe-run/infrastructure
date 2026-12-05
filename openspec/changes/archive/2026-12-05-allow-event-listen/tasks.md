# Tasks

## 1. Allow `gh event listen` (design D1, D3)

- [x] 1.1 In `scripts/tests/test_guard_gh.py`, add the issue's command with and without `--timeout 30m`, and the
  `--follow`, `--count 2` and `--subscription <id>` forms, as allowed reads. Add each `gh event subscription`
  subcommand (`create`, `delete`, `list`, `view`) as refused under `gh-allow-list`. Verify the allowed cases **fail** on
  the unchanged guard (`gh-allow-list`) and the refused ones pass
- [x] 1.2 In `scripts/tests/test_guard_grants.py`, add the issue's command with `--timeout 30m` to the plain granted
  commands. Verify it fails on the unchanged guard
- [x] 1.3 Add `("event", "listen")` to `GH_READS` in `scripts/guard.py`. Verify every test from 1.1 and 1.2 passes,
  and `uv run pytest scripts/tests/test_guard_gh.py scripts/tests/test_guard_grants.py` is green
- [x] 1.4 In `docs/development-workflow.md`, say `gh event listen` is allowed and granted: in the `gh-allow-list` row,
  and in "What the guard grants", including the subscription it creates or reuses. Verify with
  `uv run pytest scripts/tests/test_guard_docs.py`

## 2. Help for `gh event` (design D2)

- [x] 2.1 In `scripts/tests/test_guard_gh.py`, add `gh event --help` and `gh event listen --help` as allowed help
  requests. Verify they fail on the unchanged guard
- [x] 2.2 Add `"event"` to `GH_BUILTIN_GROUPS`, and update its docstring to say `event` was added from `gh` 2.106.1's
  `gh help`, with neither of its commands forwarding `--help`. Verify 2.1's tests pass

## 3. Integration

- [x] 3.1 Run `uv run scripts/check.py` and `openspec validate allow-event-listen --strict`, and verify both pass
- [x] 3.2 Verify that this session's guard (the worktree's `.claude` hook) now runs
  `gh event listen --resource https://github.com/troupe-run/infrastructure/pull/<this PR> --event com.github.pull_request.head.changed.v1 --timeout 30s`
  without a refusal, and record its exit status. On #478 with `--timeout 20s`, the hook let it run. It printed
  "Listening for events." and "Timed out waiting for events.", and exited with status 8, as `gh help event listen`
  says. Before the change, the same hook refused `gh event listen` (`gh-allow-list`)
- [x] 3.3 Verify that the plan shows only `scripts/guard.py` updated in place in troupe and website. A local
  `uv run scripts/tofu.py plan` couldn't get 1Password's approval from this session ("authorization timeout"), so
  the evidence is the plan-pr job's plan on the pull request, read once the owner approves that run. For 076f7cc
  (tofu run 47490327265): "0 to add, 2 to change, 0 to destroy", `github_repository_file.guard` for
  `troupe:scripts/guard.py` and `website:scripts/guard.py`, each updated in place, and no modes to set

## Workflow follow-up

- Open a draft pull request with a Conventional title and `Closes #477`, with the evidence from 1.1, 3.2 and 3.3. Act
  on Claude's review of the last push, then mark it ready. CI must be green on all three OSes before the delivery is
  planned.
- Archive the change on the branch before merging. The owner merges by rebase and approves the `apply` job, which
  delivers `scripts/guard.py` to troupe and website.
- After the merge, comment on #477 with the pull request and the archived change, check it's closed, and check its
  roadmap card says Done.
