# Tasks

## 1. Read gh's command words as gh does (design D1, D2, D3)

- [x] 1.1 In `scripts/tests/test_guard_gh.py`, replace the pinned
  `test_a_flag_before_the_command_group_is_stepped_over_but_not_its_value` with tests that a repository before the
  group is read as gh reads it: `gh -R troupe-run/troupe pr list`, `gh --repo troupe-run/troupe pr list`,
  `gh --repo=troupe-run/troupe pr list`, `gh -Rtroupe-run/troupe pr list` and `gh pr -R troupe-run/troupe list` are
  allowed; `gh -R troupe-run/troupe pr merge 1` is owner-only; `gh -R troupe-run/infra-probe-x pr merge 1` is allowed.
  Verify the allowed cases and the throwaway case **fail** on the unchanged guard. The tests from 1.1–1.4 live in
  `scripts/tests/test_guard_gh_flags.py`: in `test_guard_gh.py` they took it past the size gate's 49,152 bytes
- [x] 1.2 Add tests pinning the owner-only fail-opens: `gh --remove-label=hold issue edit 5 -R troupe-run/troupe` and
  `gh --show-token=true auth status` are refused as owner-only. Verify both **fail** on the unchanged guard (it allows
  them)
- [x] 1.3 Add tests for the flags the reader refuses: `gh -h github.com auth token`, `gh --state open pr list`,
  `gh --hostname github.com api user`, `gh pr -h list`, `gh pr --version list`, `gh -- pr list` and `gh - pr list` are
  refused under `gh-allow-list`, and the fix names the flag and says to write it after the subcommand. Verify
  `gh -h github.com auth token` **fails** on the unchanged guard (it allows it)
- [x] 1.4 Add tests that what stays allowed still is: `gh -h`, `gh --help`, `gh --version`, `gh -R x`,
  `gh --help auth token`, `gh --state=open pr list`; and that `gh --version pr merge 1` and
  `gh pr --help merge 1` are judged as `pr merge` (owner-only), and `gh -R --help pr merge 1` is too. Add that
  `gh -R troupe-run/infra-probe-x api -X DELETE repos/troupe-run/troupe` is judged by its endpoint (refused), not by
  the `-R` value
- [x] 1.5 Write the reader in `scripts/guard_gh_words.py` (`GhWords`: group, sub, rest in cobra's order, refusal),
  with its tables' docstrings naming gh 2.108.0 / cobra 1.10.2 and what to check when gh is updated. Use it in
  `gh_decision`, pass `rest` to `_gh_command_decision` and `_gh_api_decision`, and add the group flags to the api
  reader's value flags. Verify every test from 1.1–1.4 passes, and `uv run pytest scripts/tests/test_guard_gh.py` is
  green

## 2. pr-closes-issue and the grant use the reader (design D4)

- [x] 2.1 In `scripts/tests/test_guard_pr_description.py` (or the file holding pr-closes-issue's command tests), add
  that `gh -R <this repository> pr create --body x` and `gh pr -R <this repository> create --body x` are refused
  under `pr-closes-issue`, and `gh -R other/repo pr create --body x` isn't checked. Verify the first two **fail** with
  1.5 in place and `pr_closes_issue` unchanged
- [x] 2.2 In `scripts/tests/test_guard_grants.py`, add `gh -R troupe-run/troupe pr list` and
  `gh pr -R troupe-run/troupe list` as granted, and `gh -h github.com auth token` and `gh --state open pr list` as not
  granted. Verify the granted ones **fail** on the unchanged grant
- [x] 2.3 Use the reader in `pr_closes_issue` (`scripts/guard_pr.py`) and in the gh grant and its message
  (`scripts/guard_claude.py`, `scripts/guard.py`). Verify 2.1 and 2.2 pass, and
  `uv run pytest scripts/tests/test_guard_pr_description.py scripts/tests/test_guard_grants.py` is green

## 3. Read git's global options from git's table (design D5, D6)

- [x] 3.1 In `scripts/tests/test_guard_force_push.py`, add that `git --namespace x push --force origin main` and
  `git --attr-source HEAD push -f origin main` are refused under `force-push`. Verify they **fail** on the unchanged
  guard
- [x] 3.2 In `scripts/tests/test_guard_git_hooks.py` (or the file holding skip-hooks' command tests), add that
  `git --namespace x commit -n`, `git --shallow-file f commit -n`, `git --config-env core.hooksPath=HOOKS commit` and
  `git --config-env=core.hooksPath=HOOKS commit` are refused under `skip-hooks`, and
  `git --config-env user.name=NAME status` is allowed. Verify the refused ones **fail** on the unchanged guard
- [x] 3.3 Add that `git --frobnicate x status` and `git -C=x status` are refused as `command-unparseable`, and
  `git --no-pager log`, `git -C ../other --git-dir=.git status`, `git --exec-path=/x status` and
  `git -c user.name=x status` are allowed
- [x] 3.4 Rewrite `_git_subcommand` (`scripts/guard_shell.py`) from git 2.56.1's `handle_options` tables, returning
  the first option it can't place; add the `command-unparseable` check to `shell_decisions`; extend `skip_hooks` to
  `--config-env`. Verify 3.1–3.3 pass, and
  `uv run pytest scripts/tests/test_guard_force_push.py scripts/tests/test_guard_git_hooks.py` is green

## 4. Docs and integration

- [x] 4.1 In `docs/development-workflow.md`, say how flags before a gh subcommand are read and refused (the
  `gh-allow-list` row and "Which commands the guard reads"), that `--config-env` setting `core.hooksPath` is refused
  (`skip-hooks` row), and that an unlisted git global option is `command-unparseable` (its row). "Which commands the
  guard reads" moves to its own page, `docs/guard-commands.md` (listed in README.md), so development-workflow.md
  shrinks under its `size.allow` ceiling, which is lowered to 74,752 (the owner's direction to split rather than
  raise; #354 keeps the rest). Verify with `uv run pytest scripts/tests/test_guard_docs.py`
- [x] 4.2 Verify this session's hook allows `gh -R troupe-run/troupe pr list --limit 1` (refused before the change,
  `gh-allow-list`), and record the result. On 2026-12-23, with this worktree's guard, the hook let it run without a
  prompt; it printed troupe#910's row and exited 0
- [x] 4.3 Run `uv run scripts/check.py` (with the full-check slot) and
  `openspec validate read-command-flag-values --strict`, and verify both pass, the size gates included
- [x] 4.4 Verify the PR body names the expected plan (0 add, 18 change, 0 destroy): `github_repository_file.guard`
  updated in place for `scripts/guard.py`, `guard_claude.py`, `guard_gh.py`, `guard_gh_words.py`, `guard_pr.py` and
  `guard_shell.py` in each of troupe, website and claude-plugins. The local plan needs the owner's 1Password approval,
  so the evidence is the pull request's CI plan (owner's route through the orchestrator, 2026-12-23, as in #592).
  Done: #653's body names it

- [x] 4.5 Move how the guard reads commands to a new `guard-commands` capability (design D7): its delta adds the five
  new requirements and, word for word, `development-workflow`'s "The rules reach every command a shell line runs"
  and "A git or gh command the guard can't read is refused", which `development-workflow`'s delta removes. Point the
  guard modules' spec citations at it. Verify `openspec validate read-command-flag-values --strict` passes, and that
  archiving a copy of `openspec/` leaves `development-workflow` at 94,956 bytes and `openspec validate --specs
  --strict` passing (done 2026-12-23: 38 passed). Lower its `size.allow` ceiling to 95,232 in the archive commit

## Workflow follow-up

- Open a draft pull request with a Conventional title and `Closes #601`, with the evidence from 1.2, 1.3, 3.1, 4.2 and
  the expected plan. Act on Claude's review of the last push, archive into the last implementation commit, then mark
  it ready. CI must be green on all three OSes before the delivery is planned.
- Check the plan the pull request's CI posts against 4.4's list: 0 to add, 18 to change, 0 to destroy, each an
  update in place of one of the six modules in troupe, website or claude-plugins.
- After the merge, comment on #601 with the pull request and the archived change, check it's closed, and check its
  roadmap card says Done.
