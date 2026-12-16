# Proposal

Issue: #592.

## Why

The 0.6.0 time sweep (2026-12-16) found that archiving each OpenSpec change in a commit of its own cost about 90
review rounds (about 6 hours) across the org. In troupe and claude-plugins it also cost a full check and a slot turn,
plus a push and its CI, on every pull request. Nothing in the guard asks for a separate commit. `archive-incomplete`
refuses only an archived change with an unticked task, and `commit-branch-change` accepts a change archived on its
branch in any commit. The separate commit comes from the workflow's wording and habit.

The owner decided (2026-12-16, option B with one change): once the review is clean, the archive is amended into
the last implementation commit and lease-pushed, and that push is still reviewed. A push whose only difference from
the last checked head is the archive (moves under `openspec/` and spec syncs, no runtime code) must not run the full
CI set again, locally or in a pull request's CI. The merge queue still runs everything.

## What Changes

- **The workflow says where the archive goes.** Once the review of the last push leaves nothing open, the change is
  archived into the last implementation commit (`git commit --amend`), not a commit of its own, and lease-pushed
  before the pull request is marked ready. A finding on that push is fixed in the commit it belongs to, and the
  archive stays where it is. This goes in `docs/pull-requests.md` (with a line in development-workflow.md's
  "Claude's review"), the pull-requests spec, `openspec/config.yaml`'s context, CLAUDE.md and the README's "Ask for
  one plan approval" (design D1).
- **The commit check trusts HEAD only when it knows HEAD was checked** (guard, `commit_checks`). The hook already
  scopes a commit by its staged paths against HEAD, so an archive-only amend runs only the `openspec` scope. Scoping
  that way is safe only when HEAD's tree was itself checked. The guard now records the tree of every commit whose
  check passed or was skipped. It scopes by staged paths only when HEAD's tree is in that record, or HEAD is on
  `origin/main`. Otherwise, or when it can't tell, it runs the full check (design D2, D3).
- **A ready pull request's archive push isn't tested again in full** (new delivered `scripts/ci_paths.py`, and
  `.github/workflows/ci.yml`). On a `synchronize`, `changes` scopes by the diff from the previous head when that
  head passed CI, the diff touches only `openspec/`, and the merge base hasn't moved. In every other case it scopes
  by the pull request's whole diff, as today. The required `check` and `guard tests` still report (design D4, D5).
- **The guard's SessionStart hint** names the new order (archive in the last commit, then mark ready) (design D1).

Out of scope:
- `archive-incomplete`, the specs-synced and Purpose checks (`capability-label`, `openspec-strict`) are unchanged.
- troupe's and website's `ci.yml`, which are each repository's own: each gets a follow-up issue, on the board, to
  call the delivered `scripts/ci_paths.py` (design D6). claude-plugins' full check takes seconds and has no scopes,
  so it has nothing to save.
- The worker and orchestrator skills, which aren't in a repository: the coordinator edits them, from the lines this
  change's tasks list.
- The merge queue and pushes to `main`, which run as today.

## Capabilities

### New Capabilities

- `commit-checks`: when the pre-commit check may scope by staged paths (a HEAD known to be checked), and the record
  of checked trees. A new spec, because `development-workflow` is at its size cap (#353).
- `ci-paths`: which diff a pull request's CI scopes by, so a ready pull request's push that changes only `openspec/`
  since a head that passed CI runs only what that push needs. A new spec, because `ci-apply` would cross the size
  gate's 48 KiB block.

### Modified Capabilities

- `pull-requests`: where the archive goes (amended into the last implementation commit before marking ready).
- `guard-delivery`: `scripts/ci_paths.py` is one of the delivered files.

## Impact

- `scripts/guard.py` (delivered): `commit_checks` reads and writes the checked-tree record; the SessionStart hint's
  text. #591 and #593 change guard.py later, and touch neither.
- `scripts/ci_paths.py` (new, delivered) and its tests; `tofu/guard_delivery.tf` adds it to `guard_files`. The
  delivery reaches every target in `guard_targets`: troupe, website and claude-plugins. The plan shows the changed
  `scripts/guard.py` and the new `scripts/ci_paths.py` once per target.
- `.github/workflows/ci.yml` (this repository's own).
- `docs/development-workflow.md`'s "What a commit runs" section moves to a new `docs/commit-checks.md`, which gains
  the checked-tree record and `ci_paths.py`. development-workflow.md is at its size cap, and the owner's standing
  rule is to split rather than raise one (#354). The archive order goes in `docs/pull-requests.md`, with
  `openspec/config.yaml`, CLAUDE.md and README.md. The two doc tests that read the moved section read the new file.
- `org-profile/CONTRIBUTING.md`, the org's guide, which the plan writes to troupe-run/.github: steps 4 and 5 say
  the archive goes in the last commit, before marking ready.
- Follow-up issues: troupe `ci.yml`, website `ci.yml`.
