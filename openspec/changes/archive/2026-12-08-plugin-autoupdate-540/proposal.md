# Proposal

## Why

plugin-settings-531 enables the org's plugins in each governed repository's `.claude/settings.json` from
`tofu/claude-plugins.json`, but leaves the marketplace's `autoUpdate` out (its design D6). Claude Code doesn't
auto-update a third-party marketplace by default, so each person stays on the version they installed until they
update by hand, and sessions on different machines drift apart.

Owner decision, 2026-12-08 (#540): turn it on. Merging a release pull request in claude-plugins becomes the one
control point: nothing unreleased reaches anyone, and every released change reaches every session without anyone
acting. `troupe-coordination` is a contract between the worker and orchestrator skills, so two sessions on different
versions would disagree; auto-update keeps them on the same one. The cost is that a bad release reaches every new
session until it is reverted and released again. Leaving it off, with each person running
`/plugin marketplace update troupe-run`, was rejected because versions drift between sessions and machines.

## What Changes

- **The policy turns auto-update on**: `tofu/claude-plugins.json` sets `"autoUpdate": true` on the `troupe-run`
  marketplace. The generator already takes the key and writes it to the marketplace entry when present.
- **The generated settings carry it**: this repository's `.claude/settings.json` and each target's copy in
  `tofu/claude-settings/` get `"autoUpdate": true` on the `troupe-run` entry of `extraKnownMarketplaces`. Nothing else
  in them changes.
- **The tests pin it**: the real policy, and every repository's generated settings, set auto-update on.
- **The docs** (`docs/claude-plugins.md`) say that once a plugin is installed, Claude Code refreshes the marketplace
  after a session starts and updates the plugin when a release changes its version, and that the new version loads
  after `/reload-plugins` or at the next launch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `claude-plugins`: the policy turns on auto-update for the `troupe-run` marketplace, so every governed repository's
  settings carry it.

## Impact

- **Delivered file:** `.claude/settings.json` changes in every guard target: troupe, website and claude-plugins. The
  plan shows one change to it per target, adding only `autoUpdate` to the marketplace entry, and no other delivered
  file changes.
- **This repository:** its own `.claude/settings.json` gains the same key.
- **Code:** `tofu/claude-plugins.json`, `tofu/claude-settings/*.json` (generated), `.claude/settings.json`
  (generated keys), `scripts/tests/test_claude_settings.py`, `docs/claude-plugins.md`. `scripts/claude_settings.py`
  is unchanged.
- **Sessions:** a person who has installed a troupe-run plugin gets each released version without acting. Until
  claude-plugins makes its first release (#521), both plugins stay at `0.1.0`, so there is nothing to update to and
  nothing changes for anyone. Anyone who has turned plugin updates off on their machine (`DISABLE_AUTOUPDATER` and
  the like) keeps updating by hand. Claude's review in CI reads user settings only, so it is unaffected.
- **Order:** stacked on plugin-settings-531 (#533), which adds the policy and the generator; this change rebases
  onto `main` once that has merged and applied.
