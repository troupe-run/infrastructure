# Proposal

## Why

Claude's review reads some of its inputs from the base branch, so that a pull request can't steer its own review. But
once a pull request merges, those inputs steer every later review. No governed repository protects them, so a pull
request that changes one can still be queued by the merge App without the owner (#603, found during #587):

- **`.gitattributes`.** The review treats a file the base marks `generated-by` as data, which it needn't read. A pull
  request that marks `scripts/x.py` generated could auto-merge, and the next pull request's changes to `scripts/x.py`
  would then go unread. `git check-attr --source` reads nested `.gitattributes` files too: `sub/.gitattributes` with
  `*.py generated-by=…` marks `sub/a.py` (checked 2026-12-23).
- **The review session's own configuration.** Before the review starts, the action puts back from the base branch
  `.claude/`, `.husky/`, `CLAUDE.md`, `CLAUDE.local.md`, `.mcp.json`, `.claude.json`, `.gitmodules` and `.ripgreprc`
  (the plan step's `RESTORED`). The review session runs with these: `.mcp.json` adds MCP servers to it, `.ripgreprc`
  can hide paths from its Grep, and the prompt has it read `CLAUDE.md` as check 5's instructions. Only `.claude/` is
  protected (and `**/.mcp.json` in claude-plugins).

The owner chose on 2026-12-23 to protect all of them in every governed repository (#603, option A), `CLAUDE.md`
included. That sends about 16 pull requests a month to the owner (CLAUDE.md's commits in the last 30 days, across the
four repositories).

## What Changes

- `auto-merge.toml`'s `[defaults] protected` gains `**/.gitattributes`, and each restored path both as itself and as a
  directory (`CLAUDE.md`, `CLAUDE.local.md`, `.mcp.json`, `.claude.json`, `.ripgreprc`, `.gitmodules`, `.husky`,
  `.claude`, each also with `/**`), for troupe, infrastructure, website and claude-plugins (design D3).
- `docs/protected-scripts.md` stops calling `.gitattributes`'s protection a gap.
- A test fails when a path the review workflow restores from the base isn't protected in every governed repository, so
  a path added to `RESTORED` (when the pinned action adds one) has to be protected too.
- `docs/pull-requests.md`'s "Auto-merge" list names what steers the review.
- Out of scope (the owner's to decide whether to file): `**/fixtures/**` in `generated` leaves code under any
  `fixtures/` out of the size limits; the review's skip list matches lockfile and state names in any directory; test
  files have no line limit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge-protected`: an added requirement, that what steers Claude's review is protected in every governed
  repository.

## Impact

- `auto-merge.toml` (protected: the owner queues this pull request), `scripts/tests/test_auto_merge_config.py`,
  `scripts/tests/test_auto_merge.py`, `docs/pull-requests.md`.
- No delivered file changes, so no guard delivery to troupe, website or claude-plugins. The rule reads
  `auto-merge.toml` from infrastructure's main, so the new entries apply to all four repositories once this merges.
- No OpenTofu resource changes: the plan shows no changes.
- Pull requests that change only `CLAUDE.md` stop being auto-merged and wait for the owner.
