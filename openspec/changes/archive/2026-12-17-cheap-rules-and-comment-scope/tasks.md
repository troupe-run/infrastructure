# Tasks

## 1. Cheap rules before the check (#591)

- [x] 1.1 Order tests first, failing on main: in a hook-installed test repository whose `scripts/check.py` records
  that it ran, a commit with a wrong schema type, a non-conventional message, and one leaving out an unstaged
  tracked edit are each refused with the check not run, and a conforming commit runs the check once, after the
  message rules; a merge commit runs the check. Record main's failures here.
  `scripts/tests/test_guard_commit_order.py`, run on main's guard 2026-12-17: 3 failed (the schema type, the
  message and the merge commit), 2 passed (partial staging and a conforming commit, already right on main).
- [x] 1.2 Move `commit_checks`, which begins with the staging refusal, from the end of `run_pre_commit` to the end of
  `run_commit_msg` (design D1); 1.1's tests and every
  existing `test_guard_git_hooks.py` and `test_guard_commit_rules.py` test pass (record counts).
  186 passed (the three files). Four `test_guard_git_hooks.py` tests that call `run_commit_msg` to judge only the
  message rules now pass the check through a stub in their helper, `commit_msg_with_index`.
  The first full check caught `test_a_commit_in_another_worktree_is_still_checked_while_an_override_is_pending`:
  the override log named the action `commit message: ...`. The check is now judged as `commit on <branch>`, as
  before; `test_guard_overrides.py` passes.
  #606's review: the staging refusal had also been split into `pre-commit` as `commit_staging`, so a one-shot
  `commit-checks` override was spent there and the edit refused again in `commit-msg`. The split is undone;
  `test_one_commit_checks_override_excuses_an_unstaged_edit_through_both_hooks` failed before and passes after.

## 2. Comment-only Python changes (#593)

- [x] 2.1 `comment_only(head, staged)` (design D2), with tests: a changed or added `#` comment and an added comment
  line are comment-only; a docstring, each steering comment (`# type: ignore`, `# noqa`, `# pragma`, `# mypy:`,
  `# fmt:`, an encoding line, a shebang), a code change beside a comment, an indentation change, a new file, a
  deleted file and an untokenizable file on either side are not.
  `scripts/tests/test_guard_comment_only.py`: 5 comment-only cases and 21 that aren't, among them a utf-8
  encoding line, which only the encoding rule catches (latin-1 already changes tokenize's encoding token). With
  `STEERING_COMMENT` or `ENCODING_COMMENT` made to match nothing, exactly the cases each rule covers turn comment-only.
- [x] 2.2 `check_paths` reads `[comments]` (design D3), with a test for each malformed form (unknown key, `scopes`
  missing, empty, not a list of strings, an undeclared scope) naming the problem, and one that a declaration without
  it parses as before.
  7 malformed forms (also `comments` as a key rather than a table), each naming its problem with a fix naming
  `[comments]`; `test_guard_check_paths.py` passes unchanged.
- [x] 2.3 `check_scope` takes the comment-only test (design D4), with tests: comment-only in an unnamed path runs the
  comment scopes; with a `docs` path it runs both, sorted; a skipped comment-only path stays skipped; no `[comments]`
  or no test means the full check; the test isn't called for a non-`.py` path or without `[comments]`.
  6 tests with a recording test function, which is never asked about a skipped, non-`.py` or not-opted-in path.
- [x] 2.4 The commit hook passes a HEAD-versus-index test, and the announcement says `(comments only)`; a
  hook-installed test repository opted in commits a comment-only change running `--scope gates`, and a docstring,
  `# type: ignore`, new-file and untokenizable change each running the full check.
  The hook announces `only src/core.py (comments only) is staged; running scripts/check.py --scope gates`; the four
  other cases announce the full check. Parameter renamed `is_comment_only` so it doesn't shadow `comment_only`.
- [x] 2.5 `check-scope --base <rev>` judges against the merge base (design D4); tests: comment-only with `--base`
  answers the comment scopes, without it the full check, and an unreadable base the full check.
  `base_comment_test` in guard_commits.py; 3 cases (`scope=gates`, `scope=full`, `scope=full`).

## 3. Docs, sizes and the check

- [x] 3.1 `docs/commit-checks.md` says the check runs in `commit-msg` after the message rules, and how to declare
  `[comments]` and pass `--base`; `docs/development-workflow.md`'s hook and `commit-checks` rows agree; the docs
  tests pass.
  `test_guard_docs.py`: 8 passed.
- [x] 3.2 `wc -c scripts/guard*.py` shows every file under 49,152 bytes (record the sizes); ruff and mypy `--strict`
  pass.
  guard.py 46,265, guard_commits.py 38,153 (largest others: guard_shell 41,237, guard_github 36,152). ruff clean;
  mypy `--strict`: no issues in 186 source files.
- [x] 3.3 The full check passes in the commit hook of the implementation commit, with the slot (record its time).
  Passed in 165 s (5,433 passed, 25 skipped) in 3941e880's hook, 2026-12-17. The first attempt failed one override
  test (see 1.2), so nothing was committed then.
- [x] 3.4 File the troupe issue for troupe's opt-in (`[comments]` in its `scripts/check-paths.toml`, and `--base` on
  its `ci.yml` check-scope call), on the board; record its number.
  troupe-run/troupe#832, on the board (Todo).
- [x] 3.5 The PR body names the expected plan: `github_repository_file.guard` updated for `scripts/guard.py` and
  `scripts/guard_commits.py` in troupe, website and claude-plugins, 6 in-place updates, nothing added or destroyed.
  [#606](https://github.com/troupe-run/infrastructure/pull/606)'s body, "Expected plan".

## Workflow follow-up

- Archive into the last implementation commit once the review is clean, while still a draft.
- Check the PR's posted plan against 3.5's expected plan.
- After delivery, troupe's opt-in (3.4's issue) is its own pull request.
