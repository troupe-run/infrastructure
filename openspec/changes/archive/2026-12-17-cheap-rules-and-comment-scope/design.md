# Design

## Context

See proposal.md, "Why". Since #350 the commit hooks' rules live in `scripts/guard_commits.py`, and
`scripts/guard.py` runs them: `run_pre_commit` yields `commit_on_main`, `commit_branch_change`,
`unticked_archived_tasks`, `delivered_file_staged` and last `commit_checks`; `run_commit_msg` yields
`commit_message` and `schema_commit_type`. `commit_checks` first refuses tracked changes the commit leaves out, then
asks `check_scope(staged, declaration)` what to run, narrows only from a checked HEAD, and runs `scripts/check.py`.
CI's `guard.py check-scope` gets changed paths on stdin and reads the declaration from the checked-out head.

Git runs `pre-commit` before it writes the message, so no rule there can read it. guard.py is 45,309 bytes and
guard_commits.py 33,123, against the 49,152-byte gate.

## Goals / Non-Goals

**Goals:**
- No commit waits for the check and is then refused by a rule that needed no test run.
- A repository can make comment-only Python fixes cost its gates, not its tests, and nothing changes for one that
  doesn't ask.
- A small diff in the two delivered modules, each staying under the gate, with no new module.

**Non-Goals:**
- Comments in Markdown, TOML or any file other than `.py` (#593, "Out of scope").
- The check's timeout, and the time the check itself takes.
- Opting any repository in. troupe's declaration is its own pull request after delivery.

## Decisions

### D1. The check runs at the end of `commit-msg`, not `pre-commit`

`run_pre_commit` keeps its cheap rules (`commit-on-main`, the branch's change, unticked archived tasks, delivered
files). `run_commit_msg` yields `commit_message`, `schema_commit_type`, then `commit_checks`, unchanged: it still
begins by refusing tracked changes the commit leaves out, in seconds, before the check. `first_refusal` stops at the
first refusal, so a refused message never reaches the check. The staging refusal stays inside `commit_checks`, judged
once: split into `pre-commit` as well, a one-shot `commit-checks` override was spent there and the same edit refused
again in `commit-msg` (#606's review).
The check is judged as `commit on <branch>`, the action it had in `pre-commit`, not as the message, so an
override's log entry for `commit-checks` reads as before.

Git runs the two hooks together. `git commit` runs both unless `--no-verify`, which skips both. The sequencer
(`cherry-pick`, `rebase`, `revert`) either commits in-process, running neither, or spawns `git commit`, passing `-n`
unless it verifies the message, so again both or neither (git's `sequencer.c`, `run_git_commit`). `git am` runs
neither. The one difference is `git merge`, which runs `commit-msg` and not `pre-commit`: a merge commit now runs the
check, which is the safe direction.

The cost: with an editor, the message is written before the check runs rather than after. Agents commit with `-m`.

Alternatives: read the message in `pre-commit` (git hasn't written it; for `-m` it exists only in git's arguments);
run the check in both hooks and skip one (a second check, or a marker file between hooks to get wrong).

### D2. Comment-only means equal token streams, tool comments kept

`comment_only(head: bytes | None, staged: bytes | None) -> bool` in guard_commits.py tokenizes both with
`tokenize.tokenize` (bytes, so an encoding cookie is honoured) and compares `(type, string)` pairs, with `NL` tokens
and `COMMENT` tokens dropped, except a comment that steers a tool, which stays in the stream so adding, removing or
changing one differs. A steering comment is one that:

- is a shebang (`#!` on line 1) or an encoding line (PEP 263's regex on line 1 or 2), or
- contains, case-insensitively, `type:`, `noqa`, `pragma`, `mypy:` or `fmt:`, or, the same kind and as cheap to
  miss, `pyright:`, `ruff:`, `isort:`, `pylint:` or `nosec`. Matching too much only runs the full check.

Positions aren't compared, so a comment line added or removed doesn't shift the rest. `INDENT` tokens carry their
whitespace, so an indentation change differs. Spacing inside a line doesn't: no program reads it, and the scope's
gates (`ruff format --check` here) still judge it. A docstring is a `STRING` token, so it differs.

`None` on either side (new or deleted), a tokenize error, `SyntaxError` (bad indentation, a bad encoding) or
`UnicodeDecodeError` gives `False`. Rename detection is off, so a moved file is a deletion and an addition.

### D3. The declaration's `[comments]` table names the scopes

```toml
[scopes.gates]   # no test is tagged `gates`, so this runs every gate and no tests
paths = []

[comments]
scopes = ["gates"]
```

`check_paths` reads an optional `[comments]` table with one key, `scopes`: a non-empty list of names, each a scope
the declaration declares. Anything else is malformed (`CheckPathsError`, as for every other error). `CheckPaths` gains
`comments: tuple[str, ...] = ()`, after `tests`, so the `(name, paths)` shape check.py reads is unchanged.

Alternatives: a `comments = true` flag on each scope (a scope's paths would then mean two things); a fixed "gates only"
behaviour (the issue leaves what runs to the repository, and some may name tests).

### D4. `check_scope` takes a comment-only test, consulted last

`check_scope(paths, declaration, is_comment_only=None)`. For each path, the groups it matches decide first. A path that
matches only `[skip]` stays skipped. Otherwise, when the declaration has `[comments]`, a test was given, the path ends
in `.py`, and the test says it's comment-only, the path counts as in the `[comments]` scopes instead of what it
matched, and the announcement lists it as `<path> (comments only)`. Any other unmatched path means the full check.

Tokenizing happens only in a repository that opted in, and only for `.py` paths that would otherwise need more.

The commit hook passes a test comparing `git show HEAD:<path>` with `git show :<path>` (bytes, against the
committing index), from the same checked HEAD the rest of the narrowing needs. CI's `check-scope --base <rev>` passes
one comparing `git merge-base <rev> HEAD` with the working tree. With no `--base`, or a merge base it can't read, it
passes none.

### D5. Sizes

guard.py gains about 1 KB (the moved yield, `--base`, its reader) and stays near 46.3 KB. guard_commits.py gains about
4 KB (D2-D4) and stays near 37 KB. If either would pass 48 KB, code moves to a new module rather than the gate
rising, and that module joins `guard_files` and `GUARD_MODULES`.

## Risks / Trade-offs

- [A tool reads a comment this list doesn't name] → the comment scope still runs every gate, so a lint or type
  comment's effect is still checked; only tests are skipped. Unknown tool comments that change test behaviour are
  the residual risk, and the list errs wide.
- [Comparing with HEAD on an amend] → the staged paths are already HEAD-relative, and HEAD must be a checked tree,
  so the comparison is with a tree a check passed.
- [The check moves hooks] → the rule ids and messages are unchanged, so overrides and docs that name `commit-checks`
  still hold. A test commits through both hooks and checks the order.

## Migration Plan

1. Merge; CI applies nothing for this repository's own guard beyond its files.
2. The delivery plan shows `scripts/guard.py` and `scripts/guard_commits.py` updated in troupe, website and
   claude-plugins: 6 changes, no additions or deletions. The owner approves it.
3. troupe then opts in by its own pull request (a troupe issue on the board), adding `[comments]` and `--base` to its
   `ci.yml` call.

Rollback: revert the commit and deliver again; a declaration with `[comments]` would then be malformed in the
reverted guard, so revert any repository's opt-in first.
