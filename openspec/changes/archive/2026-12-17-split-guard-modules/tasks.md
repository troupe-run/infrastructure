# Tasks

## 1. The differential baseline, and three functions under the complexity limit

- [x] 1.1 Build the differential corpus (every string literal in `scripts/tests/*.py` that reads as a command, a path,
  or a commit or pull request text, plus each `check-paths.toml` scope) and record `origin/main`'s guard.py
  decisions over it (`shell_decisions` for Bash and PowerShell, `grantable`, `grantable_push`, `edit_decision` on
  four branches, `commit_message`, `pr_title`, `pr_description`, `check_scope`), with the network seams faked
  alike; record the corpus size, decision count and main's SHA here.
  Done 2026-12-17 on main `24db9b9ced933f3f38bbb83e9f6a9cf2748fa72d`, corpus frozen from main's tests: 1,834
  commands, 1,950 paths, 1,636 texts, 480 path sets; 20,524 decisions (sha1 `492e98f1...` of the JSON lines), judged
  in this worktree. The gh lookups (`read_push_target`, `read_review_thread`), `github_get` and `_send` fail alike
  in both runs.

- [x] 1.2 Refactor `gh_decision`, `_PowerShellReader.split` and `skip_hooks` under the complexity limit in
  guard.py, before the move (design D6); lizard shows each, and each new helper, at 25 or under (record); ruff and mypy pass.
  `gh_decision` 9, `_gh_api_decision` 15, `_gh_command_decision` 24; `_PowerShellReader.split` 24, `_comment_end` 5,
  `_single_quoted_end` 4, `_double_quoted` 7; `skip_hooks` 11, `_commit_short_no_verify` 10,
  `_config_moves_hooks_path` 8. ruff clean; mypy `--strict`: no issues.
- [x] 1.3 Show the refactor kept every decision: 1.1's corpus through the refactored guard.py is byte-identical to
  main's, and branch coverage of that run and the guard's tests reaches every branch of the refactored functions
  and their helpers (record any branch only the tests reach, and add a test for a branch nothing reaches).
  Corpus run (coverage, branch mode) 2026-12-17: byte-identical to main's 20,524 decisions. It misses the `<#`
  comment, an unclosed here-string, `--` and the long value flags in `git commit`, a `git config` without
  `core.hooksPath`, and a leading flag before gh's group; nothing reaches those (nor do `test_guard_gh`,
  `_claude`, `_nested` and `_git_hooks`), so tests now do: four commands in the skip-hooks tests, two PowerShell
  reads, and `test_a_powershell_block_comment_hides_only_what_it_encloses`,
  `test_an_unclosed_powershell_here_string_around_gh_is_unparseable` and
  `test_a_flag_before_the_command_group_is_stepped_over_but_not_its_value`, each passing on main's guard too.
  With them, the corpus and the tests together reach every branch of the ten functions; the branches only the tests
  reach are a `gh api` write to a kept throwaway repository itself and a record-keeping `gh repo` command on
  one.

## 2. The split

- [x] 2.1 Generate the ten modules and the new guard.py (design D1, D2), each opening with the source note and a
  docstring; ruff and mypy `--strict` pass, and `wc -c` shows every `scripts/guard*.py` under 49,152 bytes
  (record the sizes).
  Bytes: guard.py 45,309 (36,283 before task 3.5's re-exports); guard_facts 8,832; guard_commits 33,123; guard_shell 41,237; guard_gh_words 15,776;
  guard_pr 12,607; guard_gh 26,711; guard_push 18,615; guard_claude 15,065; guard_range 34,666; guard_github
  36,152. ruff clean; mypy `--strict`: no issues in 179 source files.
- [x] 2.2 Show the split only moved code: every line of the refactored guard.py (1.2) occurs in the new files at least
  as often as before, apart from the lines listed (imports, docstring, re-exports, and 2.3-2.5's edits); record the
  check's output.
  Straight after generating, 1 of 5,854 lines was short: guard.py's `collections.abc` import, which each module now
  writes for itself. After 2.3-2.4, 15 are short: that import, `guard_is_reviewed`'s old body (9 lines),
  `OPENSPEC_ALL_PATHS`, the three fix lines that named `scripts/guard.py`, and a comment ("guard.py stays ASCII"
  became "the guard stays ASCII").
- [x] 2.3 `GUARD_MODULES` in `guard_facts.py`, `OPENSPEC_ALL_PATHS` built from it, and `guard_is_reviewed` hashing
  guard.py and every module (design D3, D4). Tests: an edited module, a module missing on `origin/main`, and a
  module missing on disk each mean no grant; a module change selects every spec for strict validation. They fail
  before the change and pass after.
  With the old `guard_is_reviewed` body and `OPENSPEC_ALL_PATHS` put back: 4 failed (the three grant tests and
  `test_the_scope_is_what_the_range_touches[a-guard-module]`); with the change, 19 passed. The ASCII-only test
  covers the modules too.
- [x] 2.4 The gh "not listed" fix and the commit-checks timeout message name the module each list now lives in;
  their tests updated to the new text.
  `scripts/guard_gh.py` (two places) and `scripts/guard_commits.py`; one test (`test_guard_gh.py`) quotes the text.
- [x] 2.5 `conftest.py` copies every module into its throwaway repository; the ten `monkeypatch.setattr(guard,
  ...)` calls whose name another module reads patch that module (design D2), and every other test that puts the guard in
  a throwaway repository puts its modules there too.
  Ten calls in `conftest.py`, `test_guard_force_push.py`, `test_guard_review_threads.py`, `test_guard_openspec.py`
  and `test_guard_gh.py`; `github_get` and `guard_is_reviewed` keep `guard`, which reads them. `test_guard_pytest.py`'s
  project and `test_guard_claude.py`'s `reviewed` copy the modules too: without them the full check had 37 and 1
  failures. The other test changes are 1.3's, 2.3's, 2.4's and 2.8's.
- [x] 2.6 Remove `scripts/guard.py` from `[size.allow]` in `quality-gates.toml`; the size gate passes.
- [x] 2.7 Update the docs that say a list or setting lives in `scripts/guard.py` (`docs/`, `README.md`) to name its
  module; the docs gates pass.
  `docs/development-workflow.md`, `docs/commit-checks.md`, `docs/tool-versions.md`, `README.md`, and the comment
  in `.github/workflows/claude-review.yml` on its copies of `REVIEW_LABEL` and `REVIEW_BOT` (a nit from Claude's
  review, outside the diff; a grep for "in scripts/guard.py" and "(scripts/guard.py)" finds no other), with
  `RESOLVER_SHA256` in `test_claude_review_workflow.py`, which pins that step's script, moved to its new hash. The
  `oob/README.md` step that delivered guard.py on 2026-12-07 is a dated record and stays.
- [x] 2.8 Running the guard writes no bytecode into the repository that runs it, as the single guard.py never did
  (design D1): guard.py sets `sys.dont_write_bytecode` before importing a module.
  The full check found it: two `test_guard_git_hooks.py` tests commit with `git add -A`, which took in
  `scripts/__pycache__/guard_*.pyc` the hook had just written, so their commits weren't scoped as they expected.
  `test_running_the_guard_writes_no_bytecode_beside_it` fails without the line and passes with it; with it, the
  three files that failed pass (254 tests).

## 3. Delivery

- [x] 3.1 Add the ten modules to `guard_files` in `tofu/guard_delivery.tf` and to `DEPENDS_ON` in
  `scripts/guard_tests_needed.py`; a test checks that the modules guard.py imports equal `GUARD_MODULES`, are all
  delivered and are all in `DEPENDS_ON`, and fails with a module left out of any of them (spec: guard-delivery).
  `tofu fmt` and `tofu validate` pass.
  `scripts/tests/test_guard_modules.py`; with `guard_push.py` dropped from `guard_files` it fails with
  `['scripts/guard_push.py'] == []`.
- [x] 3.2 Fresh-clone check: for troupe, website and claude-plugins, clone `main` into a temp directory, put this
  branch's delivered guard files in place, and run each entry point (`pre-commit`, `commit-msg`, `pre-push`,
  `claude-pre-tool-use` with a Bash payload, `claude-session-start`, `check-scope`, `ci --help`); record each
  repository's SHA and that every entry ran (exit code and first line).
  Done 2026-12-17 on troupe `49b05eef`, website `6350ff19` and claude-plugins `09384011` (re-run on the final
  files, after 1.2 and 2.8, with the same results and no `scripts/__pycache__` left in any of them), with the delivered list
  naming the modules, on a branch `fresh-clone-check`, each through `uv run --no-project --python 3.15`. In all
  three, every entry ran and none raised: `pre-commit` exit 1, refused by `commit-branch-change` (no change for
  that branch); `commit-msg` and `pre-push` exit 0; `claude-pre-tool-use` exit 0, denying `gh pr merge 1 --admin`
  and an Edit of `scripts/guard_gh.py` (`delivered-file: this file is delivered: scripts/guard_gh.py`);
  `claude-session-start` exit 0 with its context; `check-scope` exit 0, `scope=full`; `ci --help` exit 0.
- [x] 3.3 The pull request body names the expected plan: for each of troupe, website and claude-plugins, ten
  `scripts/guard_*.py` created, `scripts/guard.py`, `.github/guard-delivery.json` and
  `.github/workflows/claude-review.yml` changed; 30 to add, 9 to change, 0 to destroy.
  Written into the pull request body, "Expected plan"; checking the posted plan against it is a follow-up below.
- [x] 3.6 The delivery probe delivers the modules with guard.py (design D5), from the note in Claude's review of
  `f9a28092`: `tofu/probe/main.tf` delivered only guard.py and guard.yml, so a probe run with
  `probe_delivery = true` would have given the probe repository a guard.py that fails on `import guard_facts`.
  `test_the_delivery_probe_delivers_the_guard_with_every_module` fails against the old `main.tf` and passes after.
  `probe_delivery` defaults to false, so the plan is unchanged.
- [x] 3.5 Every name a target's own files read as `guard.X` stays readable, and visible to mypy, after the split
  (design D2).
  The pull request's delivery preview found four missing, failing all three targets: `OPENSPEC_PIN`,
  `OPENSPEC_TIMEOUT_SECONDS` and `OpenSpecUnavailableError` (read by each target's `scripts/openspec_pinned.py`), and
  `reserved_release_branch` (imported by guard.py, but not re-exported, so troupe's mypy refused it). Each is now a
  `name as name` re-export. So that no name a target reads can go missing, guard.py now re-exports every public
  top-level name of every module, and `test_every_public_name_of_a_module_is_readable_as_guard_x` (in
  `test_guard_modules.py`) checks that, failing against the guard.py pushed before this task and passing after.
  A check of every `guard.X` in the `*.py` files of each target's main (troupe `fa0342a0`, website `98bd903c`,
  claude-plugins `09384011`) against guard.py's static exports finds none missing, each target's
  `test_openspec_pinned` passes against the new guard (26, 19 and 19), and the delivery preview passes locally
  for each target.
- [x] 3.4 A change to a module is the owner's to merge, as a change to guard.py is: `auto-merge.toml`'s defaults
  protect `scripts/guard_*.py` beside `scripts/guard.py` (a must-fix from Claude's review).
  In infrastructure `scripts/**` already covered them, and in each target the delivered list does, but the defaults
  alone didn't. `test_the_guard_and_every_module_it_imports_are_protected_everywhere` fails for website and
  claude-plugins before and passes for all four after. `auto-merge.toml` isn't delivered, so the plan is unchanged.
  `tofu/probe/main.tf` and `tofu/imports.tf` name only `scripts/guard.py` and stay: the probe's is a fixture, and
  the imports adopted files troupe already had.

## 4. Proof of no behaviour change

- [x] 4.1 Re-run 1.1's corpus through the split guard; the decisions are byte-identical to main's apart from 2.4's
  two fixes (list each differing line's rule). Record the counts here.
  20,524 decisions; 20,422 byte-identical. The other 102 are `shell_decisions` refusals by `gh-allow-list` (90, and
  12 alongside `command-unparseable`) whose fix names `scripts/guard_gh.py` where it named `scripts/guard.py`;
  each is identical once that name is swapped back. No rule or problem text differs.
- [x] 4.2 `uv run scripts/check.py` passes on the full check (with the slot); record the test count.
  Done 2026-12-17 by the hook of the amend that added 3.6 (`aa2aabf1`), the last to change anything outside
  `openspec/`: every gate passed; 5,251 tests passed, 25 skipped.

## Workflow follow-up

- Check the PR's CI plan against 3.3 once it posts.
- After the merge, check #350 closed and its card says Done; comment on it with the PR and the archived change.
