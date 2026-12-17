# Proposal

## Why

The 0.6.0 time sweep (2026-12-16) found two kinds of pull request that waited for the owner when the safe-PR rule
should have queued them, and the owner decided both the same day:

- **#585.** rerun-capacity re-runs a check that never got a runner. The re-run keeps the pull request's author as its
  `actor`, but its `triggering_actor` is `github-actions[bot]`, so "pushed by the author" refuses it. Six pull
  requests, about 38 hours, waited for nothing: a re-run uses the same head and the same event, so it can't change
  what's merged. troupe#803's CI ran three times this way.
- **#588.** Dependabot's minor and patch updates of GitHub Actions stay manual, because the workflow files they change
  are protected (owner, 2026-11-28, #427: "Actions stay manual"). Five such pull requests waited about 37 hours each,
  128 hours in all. The owner now lets the App queue them when the pull request changes only `uses:` pins.

## What Changes

- A `pull_request` run counts as the author's when its actor is the author, and its triggering actor is the author
  or, on a re-run only, an account the config lists as one of the org's own re-runners (`github-actions[bot]`, which
  rerun-capacity runs as). A run whose actor is anyone else, a real push by someone else, still refuses. The
  Dependabot path's "started by Dependabot" condition takes re-runs the same way.
- The Dependabot path accepts a changed workflow file, matched by a new config list of Actions files
  (`.github/workflows/*.yml` and `*.yaml`), when every line that changes is a `uses:` pin of an action Dependabot's
  metadata names, and nothing else in the file changes.
- Each named action's versions are read from its pins (a tag, or the version comment beside a commit SHA), and must be
  a minor or patch update that agrees with Dependabot's metadata. A new SHA pin must be the commit that the new
  version's tag names in the action's repository. A major update stays manual.
- A workflow file that passes isn't protected by `.github/**`. A delivered file, or a path a repository's own
  protected list names, still is.
- `auto-merge.toml` gains `rerunners` and `[dependabot] actions`; its "Actions stay manual" note changes. The
  development-workflow and pull-request docs say what now qualifies.

## Capabilities

### New Capabilities

- `auto-merge-dependabot`: the safe-PR rule's Dependabot path. Its ten requirements move out of `auto-merge`, word for
  word except the two this change edits, with the four new Actions requirements beside them, so `auto-merge` stays
  under the size limit (owner, 2026-12-17: split rather than raise; design D7).

### Modified Capabilities

- `auto-merge`: who may start a head's runs (re-runs by the org's own re-runners count, on either path), the
  config's new settings, and the Dependabot path's requirements removed, moved to `auto-merge-dependabot`, where
  that path accepts Actions pins in workflow files, judged by their versions and pinned commits, and a proven
  workflow file isn't protected by a default entry.

## Impact

- `scripts/auto_merge.py` (the author-push condition, config, the protected exemption) and
  `scripts/auto_merge_dependabot.py` (the starter condition, an Actions reader, the update and diff conditions), with
  their tests and recorded fixtures under `scripts/tests/fixtures/auto_merge/`.
- `auto-merge.toml`: two new settings. It and `scripts/**` are protected, so the owner queues this pull request.
- `docs/development-workflow.md`, `docs/pull-requests.md`, `README.md`; the spec citations in `auto-merge.toml` and
  the Dependabot path's modules and tests name `auto-merge-dependabot`.
- The plan: these files aren't OpenTofu inputs or delivered files, so the plan is expected to show no changes. No
  delivered file changes, so no `guard_targets` target is touched.
- Behaviour on GitHub: from the merge, the App queues a re-run-only head that otherwise qualifies, and Dependabot's
  minor and patch Actions updates in troupe, infrastructure, website and claude-plugins, where each repository's
  `AUTO_MERGE` switch says "on".
