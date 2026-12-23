# Design

## Context

The safe-PR rule reads its protected list from `auto-merge.toml` on infrastructure's main. Each entry is a glob in
which `**/` spans any number of directories, so `**/.gitattributes` matches both the root file and nested ones. A
plain name matches only at the root, and `p/**` matches what's under `p` but not `p` itself. Claude's review
(`.github/workflows/claude-review.yml`) reads `generated-by` with `git check-attr --source HEAD^1`, which reads every
`.gitattributes` in the base's tree. Its plan step's `RESTORED` copies the pinned action's `SENSITIVE_PATHS`. The
action puts those paths back from the base branch before the session starts.

## Goals / Non-Goals

**Goals:**
- No pull request that changes what steers a later review is queued without the owner, in any governed repository.
- A path the review starts restoring can't go unprotected without infrastructure's check failing.

**Non-Goals:**
- Changing how the review reads attributes or which paths it restores.
- The gaps reported to the owner on 2026-12-23 (fixtures in `generated`, the skip list's basename match, uncapped test
  lines). The owner decides whether to file them.

## Decisions

**D1. Default entries, not per-repository ones.** Every governed repository is reviewed by the same workflow, with the
same `RESTORED` set and the same attribute read, so the entries go in `[defaults] protected`. A repository's
`unprotected` list can't lift them. Alternative: one entry per repository table. Rejected, because a new governed
repository would start unprotected.

**D2. `**/.gitattributes`, not just the root file.** Nested attribute files mark paths just as the root one does
(probe, 2026-12-23: `sub/.gitattributes` with `*.py generated-by=scripts/x.py` gives `sub/a.py` that value). A macro
(`[attr]`) is honoured only at the root, which the same entry already covers. This also protects troupe's root
`.gitattributes` (`* text=auto eol=lf`), which only sets line endings: a cost accepted with option A. In
infrastructure, a change to a generator's `GENERATES` has to regenerate `.gitattributes` (its up-to-date test fails
otherwise), so widening what's marked generated is now the owner's to merge, while the generator scripts themselves
stay unprotected (`docs/protected-scripts.md`).

**D3. Each restored path as itself and as a directory.** The action restores a path whatever it is in the base: a
file, a directory or a symlink. `.claude/**` doesn't match a file or symlink named `.claude` (checked against the rule's glob), and `CLAUDE.md` doesn't
match `CLAUDE.md/x`. So each restored path `p` gets two entries, `p` and `p/**`. The existing `.claude/**` gains
`.claude`. Alternative: protect only the form each path has today. Rejected, because a symlink `.husky` pointing at an
unprotected directory would get round `.husky/**`.

**D4. The test reads `RESTORED` from the workflow.** `auto-merge.toml` lists the entries explicitly, because the rule
reads only its config. A test in `test_auto_merge_config.py` takes the plan step's `RESTORED` (the existing `restored()`
reader in `test_claude_review_workflow.py`) and checks that, in each of the four repositories, every path `p` is
protected both as `p` and as `p/x`. When a bump of the pinned action adds a path to `RESTORED`, the check fails until
`auto-merge.toml` protects it. Alternative: hard-code the list in the test. Rejected, because it would drift from the
workflow the same way the config could.

**D5. Root-only names for the restored set.** The action restores these paths at the repository's root only, and the
review session doesn't load `CLAUDE.md` files by itself (the prompt has it read the root one). So a nested `CLAUDE.md`
steers nothing and stays unprotected.

## Risks / Trade-offs

- [About 16 `CLAUDE.md` pull requests a month wait for the owner] → The owner chose this (option A, 2026-12-23).
  Many such pull requests already change a protected path anyway.
- [A bump of the pinned action grows its `SENSITIVE_PATHS` while `RESTORED` isn't updated] → No test compares the two:
  `RESTORED`'s comment names the action's source file, and the bump's own review reads it. D4 ties the protected list
  to `RESTORED`, so updating `RESTORED` is enough to make the check ask for the protection.

## Migration Plan

Merging this changes `auto-merge.toml` on main, and the rule's next run uses it. Open pull requests that change only
`CLAUDE.md` stop qualifying. To roll back, revert the pull request. Nothing is delivered and nothing is applied.
