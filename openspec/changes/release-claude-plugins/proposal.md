# Proposal

## Why

Claude Code updates an installed plugin when its version in the marketplace changes, so each plugin in
troupe-run/claude-plugins needs a version that moves only when it's released. The owner decided (2026-12-06, #521)
that those plugins are versioned with release-please, the way troupe is. release-please runs with the release App's
token and relies on the org for its environment, its labels, a ruleset that reserves its branch, and the guard's
exemption for that branch. This change is the org's part; claude-plugins' own release-please config and workflow
follow in that repository once this is applied. It finishes #528, its first step, and records progress on #521.

## What Changes

- claude-plugins gets what troupe has in `tofu/release.tf`: a `release` environment limited to `main` that no admin
  can bypass, the `RELEASE_APP_CLIENT_ID` variable, and a "release branches" ruleset that lets only the
  `troupe-run-release` App create or update `release-please--*` branches.
- claude-plugins' label set gains release-please's two labels (`tofu/labels/release.json`).
- The guard exempts claude-plugins' `release-please--*` branches from the branch-change rule
  (`RELEASE_REPOSITORIES` in `scripts/guard.py`), and the guard's deliveries wait for the release rulesets, so the
  exemption never reaches a repository before the reservation it trusts.
- Auto-merge already protects `release-please-config.json` and `.release-please-manifest.json` in every repository
  (`auto-merge.toml`'s defaults). A test now holds that for every repository whose release branches the guard
  exempts. `auto-merge.toml` itself is unchanged.
- `oob/README.md` gains the owner's steps: install `troupe-run-release` on claude-plugins before the plan is approved,
  and set `RELEASE_APP_PRIVATE_KEY` in claude-plugins' `release` environment after the apply, from the same 1Password
  item. The App table records the new repository. `oob/app-installations.json` holds each App's permissions and
  repository selection only, and neither changes, so it stays as it is.
- README, the development-workflow doc and the specs stop saying release-please runs on troupe only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `release-credentials`: the release App, its `release` environment, its client-ID variable and the release-branch
  ruleset cover claude-plugins as well as troupe.
- `labels`: release-please's labels go to each repository that releases with it: troupe and claude-plugins.
- `development-workflow`: a release branch in claude-plugins passes the branch rule, as one in troupe does.
- `teams-and-access`: what uses `troupe-run-release` includes claude-plugins' release workflow.
- `auto-merge`: release-please's config files are protected in each repository that releases with it.

## Impact

- `tofu/release.tf`, `tofu/repositories.tf` (claude-plugins' labels), `tofu/guard_delivery.tf` (`depends_on`).
- `scripts/guard.py` (`RELEASE_REPOSITORIES`). It's a delivered file, so the plan updates it in every target in
  `guard_targets`: troupe, website and claude-plugins.
- Tests: `scripts/tests/test_main_only_environments.py`, `scripts/tests/test_guard_push_and_ci.py`,
  `scripts/tests/test_auto_merge_config.py`, `scripts/tests/test_labels.py`.
- Docs: `README.md`, `docs/development-workflow.md`, `oob/README.md`.
- The org: claude-plugins gains an environment, a variable, a ruleset and two labels; nothing on troupe changes except
  the delivered `scripts/guard.py`.
- Owner: the App installation before the plan's approval, and the key after the apply.
- Follow-up in troupe-run/claude-plugins (#521's second step): its `release-please-config.json`, manifest and release
  workflow, with `signoff` set as troupe's is, because claude-plugins requires DCO.
