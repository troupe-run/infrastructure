# Tasks

## 1. Cheap rules before the check (#591)

- [ ] 1.1 Order tests first, failing on main: in a hook-installed test repository whose `scripts/check.py` records
  that it ran, a commit with a wrong schema type, a non-conventional message, and one leaving out an unstaged
  tracked edit are each refused with the check not run, and a conforming commit runs the check once, after the
  message rules; a merge commit runs the check. Record main's failures here.
- [ ] 1.2 Split the staging refusal out of `commit_checks` as `commit_staging` (still called first inside it), end
  `run_pre_commit` with it, and yield `commit_checks` last in `run_commit_msg` (design D1); 1.1's tests and every
  existing `test_guard_git_hooks.py` and `test_guard_commit_rules.py` test pass (record counts).

## 2. Comment-only Python changes (#593)

- [ ] 2.1 `comment_only(head, staged)` (design D2), with tests: a changed or added `#` comment and an added comment
  line are comment-only; a docstring, each steering comment (`# type: ignore`, `# noqa`, `# pragma`, `# mypy:`,
  `# fmt:`, an encoding line, a shebang), a code change beside a comment, an indentation change, a new file, a
  deleted file and an untokenizable file on either side are not.
- [ ] 2.2 `check_paths` reads `[comments]` (design D3), with a test for each malformed form (unknown key, `scopes`
  missing, empty, not a list of strings, an undeclared scope) naming the problem, and one that a declaration without
  it parses as before.
- [ ] 2.3 `check_scope` takes the comment-only test (design D4), with tests: comment-only in an unnamed path runs the
  comment scopes; with a `docs` path it runs both, sorted; a skipped comment-only path stays skipped; no `[comments]`
  or no test means the full check; the test isn't called for a non-`.py` path or without `[comments]`.
- [ ] 2.4 The commit hook passes a HEAD-versus-index test, and the announcement says `(comments only)`; a
  hook-installed test repository opted in commits a comment-only change running `--scope gates`, and a docstring,
  `# type: ignore`, new-file and untokenizable change each running the full check.
- [ ] 2.5 `check-scope --base <rev>` judges against the merge base (design D4); tests: comment-only with `--base`
  answers the comment scopes, without it the full check, and an unreadable base the full check.

## 3. Docs, sizes and the check

- [ ] 3.1 `docs/commit-checks.md` says the check runs in `commit-msg` after the message rules, and how to declare
  `[comments]` and pass `--base`; `docs/development-workflow.md`'s hook and `commit-checks` rows agree; the docs
  tests pass.
- [ ] 3.2 `wc -c scripts/guard*.py` shows every file under 49,152 bytes (record the sizes); ruff and mypy `--strict`
  pass.
- [ ] 3.3 The full check passes in the commit hook of the implementation commit, with the slot (record its time).
- [ ] 3.4 File the troupe issue for troupe's opt-in (`[comments]` in its `scripts/check-paths.toml`, and `--base` on
  its `ci.yml` check-scope call), on the board; record its number.
- [ ] 3.5 The PR body names the expected plan: `github_repository_file.guard` updated for `scripts/guard.py` and
  `scripts/guard_commits.py` in troupe, website and claude-plugins, 6 in-place updates, nothing added or destroyed.

## Workflow follow-up

- Archive into the last implementation commit once the review is clean, while still a draft.
- Check the PR's posted plan against 3.5's expected plan.
- After delivery, troupe's opt-in (3.4's issue) is its own pull request.
