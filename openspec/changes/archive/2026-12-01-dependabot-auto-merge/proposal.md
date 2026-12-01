# Proposal

## Why

The safe-PR rule refuses every Dependabot pull request, so each minor or patch bump waits for the owner, who merges it
unchanged: 12 in the dry-run week (#427), and 20 Dependabot pull requests open across troupe, infrastructure and
website on 2026-12-01. Three conditions stop them (auto-merge run 46586899244, and `judge --every` on troupe#579,
infrastructure#440 and website#171): their commits are a bot's, their runs are started by `dependabot[bot]` (and by
`troupe-run-dependabot[bot]` when it links the issue) rather than the author, most change a root `pyproject.toml` or
`package.json`, which are protected, and Claude's review skips bots' pull requests, so its coverage is `unknown`.
The owner decided Dependabot's minor and patch updates should go through (2026-11-28 on #427; 2026-12-01 for 0.y
versions and the review). Issue #447, split from #427.

## What Changes

- A **Dependabot path** in the rule, taken only when the pull request's author is Dependabot's GitHub account (read
  from the API: a `Bot` with database id 49699333), never from the title or branch name. On it:
  - **Commits:** each commit is authored by Dependabot's account, committed by GitHub (`web-flow`), verified as
    GitHub-signed, and signed off. Replaces "every commit is a person's" for this path only.
  - **Pushers:** every `pull_request` run for the head was started by `dependabot[bot]` or by
    `troupe-run-dependabot[bot]` (which can't push: Issues and Pull requests only). Replaces "pushed by the author".
  - **The update:** every dependency in Dependabot's `updated-dependencies` metadata is a minor or patch update, by
    its version numbers and by Dependabot's own `update-type`, both. In 0.y.z, a y bump counts as minor and a z bump
    as patch; 0 → 1 is major (owner, 2026-12-01). A major, a missing or unreadable metadata block, or a version that
    can't be compared is refused.
  - **The diff:** only dependency manifests (`pyproject.toml`, `package.json`) and lockfiles (`uv.lock`,
    `package-lock.json`) change, and each manifest change is only the version specifier of a dependency the metadata
    names. Both sides of each manifest are parsed; anything else changed (a script, a tool setting, an added or
    removed dependency, a URL source) is refused. A root manifest that passes this is allowed though protected.
  - **No review needed:** this mechanical check replaces Claude's review on this path (owner, 2026-12-01).
  - Everything else is unchanged: ready, once per head, every required check green, no open conversation, archived,
    the issues it closes, every other protected path (so an Actions bump, which changes `.github/workflows`, stays
    manual), size and complexity.
- `auto-merge.toml` gets a strict `[dependabot]` table: which update types qualify, the manifest and lockfile globs,
  and the accounts that may start its runs, each with the owner decision it records.
- The queued or dry-run comment names the path it judged.
- The workflow doc's auto-merge section says what qualifies for Dependabot.
- Release-please pull requests and every other bot's stay refused as today.

## Capabilities

### New Capabilities

### Modified Capabilities
- `auto-merge`: a Dependabot path with its own commit, pusher, update and diff conditions; the protected and review
  conditions say how they apply on it; the config requirement covers the new table.

## Impact

- `scripts/auto_merge.py` (the path choice, the GraphQL author fields), a new `scripts/auto_merge_dependabot.py` (the
  path's conditions and the manifest parsers), and `scripts/auto_merge_git.py` (the clone and complexity code, moved
  unchanged from `auto_merge.py` to keep it under the size gate), `auto-merge.toml`, their tests and recorded fixtures of real
  Dependabot pull requests, `docs/development-workflow.md`. No `tofu/` change, so no plan.
- `auto-merge.toml` and `scripts/**` are protected, so the owner merges this one.
- After the merge, the next run queues the open Dependabot minor and patch updates whose checks are green. Its
  dry-run against the 20 open ones is posted on the pull request before it's marked ready.
- #427 stays open for the test-only size limit and the narrower `scripts/**` protection.
