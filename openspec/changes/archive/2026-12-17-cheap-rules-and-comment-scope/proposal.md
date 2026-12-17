# Proposal

## Why

The 0.6.0 time sweep (2026-12-16) found two ways the commit hook spends minutes it needn't. The full check runs in
`pre-commit`, before git has written the message, so a wrong commit type (`schema-commit-type`) or a non-conventional
message is refused only after a passing check: troupe #746 threw away a 593 s check that way, and #747 a 13,171-test
run (#591). And a commit that changes only `#` comments in Python files runs the full check, because `check_scope`
decides from paths alone: troupe's core source has no scope, so each comment-only review fix runs ~13,000 tests
(median 510 s), and #772's comment fixes ran 4 full checks (#593).

## What Changes

- **Cheap rules first (#591).** The commit hook runs every rule that needs no test run before `scripts/check.py`,
  never after. The check moves from the end of `pre-commit` to the end of `commit-msg`, after the message rules
  (`commit-message`, `schema-commit-type`), which read the message from the file git passes that hook. `pre-commit`
  keeps its cheap rules (`commit-on-main`, the branch's change, unticked archived tasks, delivered files), and the
  check still begins by refusing tracked changes the commit leaves out, so each still refuses in seconds. A wrong type or partial
  staging is refused with no check run.
- **Comment-only Python changes (#593).** A repository may add a `[comments]` table to `scripts/check-paths.toml`
  naming the declared scopes a comment-only change runs. A staged `.py` file is comment-only when its `tokenize`
  stream, with `COMMENT` and `NL` tokens dropped, equals its HEAD version's. Comments that steer a tool (`# type:`,
  `# noqa`, `# pragma`, `# mypy:`, `# fmt:`, an encoding line, a shebang) and docstrings count as changes. A new,
  deleted or untokenizable file, or one that isn't `.py`, isn't comment-only. When in doubt, the full check runs.
- A comment-only file that the declaration skips stays skipped; any other comment-only file runs the `[comments]`
  scopes in place of what its path would need.
- `guard.py check-scope` takes `--base <rev>`, so CI can compare with the merge base and give the commit hook's
  answer. Without it, or without `[comments]`, nothing changes.
- No repository opts in here. troupe's opt-in is its own pull request after this delivers (a troupe issue on the
  board).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `commit-checks`: the commit hook runs the rules that need no test run before the check; a repository may declare
  what a comment-only Python change runs, and CI's check-scope can give the same answer from a base (ADDED
  requirements). The first sits here, not in `development-workflow`, whose main spec is at its size ceiling.

## Impact

- `scripts/guard.py` (`run_pre_commit`, `run_commit_msg`, `check-scope --base`) and `scripts/guard_commits.py`
  (`commit_checks` reads the comment-only test; `check_paths` reads `[comments]`; `check_scope`
  takes a comment-only test). Both stay under the 48 KB size gate; no module is added.
- Tests in `scripts/tests/` for the order and each comment case.
- `docs/commit-checks.md` and `docs/development-workflow.md` say where the check runs and how to declare
  `[comments]`.
- **Delivered files.** `scripts/guard.py` and `scripts/guard_commits.py` are delivered to every target in
  `guard_targets`: troupe, website and claude-plugins. The plan after merge shows one update per file per target:
  6 changes. The hooks themselves (`.githooks/*`) don't change.
- A `git merge` that makes a merge commit runs `commit-msg` but not `pre-commit`, so it now runs the check too.
