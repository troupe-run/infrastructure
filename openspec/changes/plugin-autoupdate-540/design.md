# Design

## Context

See proposal.md for why. What this builds on:

- plugin-settings-531 (#533) added `tofu/claude-plugins.json` and `scripts/claude_settings.py`. The policy's
  `marketplace` already accepts an optional Boolean `autoUpdate`, refuses any other type, and the generator writes it
  to the marketplace's `extraKnownMarketplaces` entry only when present. Its design D6 left the key out until the
  owner decided it with #521.
- The Claude Code docs, read 2026-12-08 (discover-plugins, "Keep plugins updated"; plugins/loading):
  - "Plugins update automatically when the marketplace they came from has auto-update turned on. After a session
    starts, Claude Code refreshes those marketplaces and updates the on-disk copies of the plugins you installed from
    them." The loading page puts it in the background, after a random delay.
  - Auto-update is off by default for every marketplace except the official ones; an `extraKnownMarketplaces`
    entry's `autoUpdate` takes precedence over the per-machine toggle in `/plugin`.
  - An update replaces the cached copy only when the plugin's computed version differs from the installed one: the
    `version` in `plugin.json` first, then the marketplace entry's. Both troupe-run plugins set `version` (`0.1.0`
    today), so a commit to claude-plugins' `main` reaches nobody until a release bumps it.
  - "When you see `Plugin updated: <name> · Run /reload-plugins to apply`, run `/reload-plugins` in that session.
    Whether or not you reload, the new versions load on your next launch."
  - `DISABLE_AUTOUPDATER=1` and similar variables turn the background pass off on a machine.
- The installed set is unchanged: enabling still installs nothing, and auto-update only updates plugins a person has
  already installed.

## Goals / Non-Goals

**Goals:**
- Every session that has a troupe-run plugin installed moves to each released version without anyone acting.

**Non-Goals:**
- Installing plugins for anyone, or pinning a version.
- Making releases: claude-plugins' release-please setup is #521.
- Overriding a person's own choice to turn updates off on their machine.

## Decisions

### D1. Set the key in the policy, not per repository

`autoUpdate` is a property of the marketplace, which every governed repository shares, so it stays on the policy's
`marketplace` object and the generator copies it into every repository's settings. A per-repository setting would let
two repositories' sessions run different versions of the same contract, which is the drift this change removes.

### D2. Pin it in the tests

The real-policy test compares the real policy with the tests' `POLICY`, so `POLICY` gains `"autoUpdate": true` and
the test fails if the real policy drops it or sets it to `false`; it is renamed
`test_the_real_policy_is_the_expected_one_with_auto_update_on` for what it now checks. A new test checks every
generated repository's marketplace entry carries `"autoUpdate": true`, and
`test_auto_update_is_left_out_when_the_policy_leaves_it_out` keeps the omitted case, on a policy without the key. The
generator is unchanged.

### D3. The docs say when an update arrives and when it loads

`docs/claude-plugins.md` replaces "You get a new copy of a plugin only when its version changes (`claude plugin
update`)" with: the marketplace updates automatically; after a session starts, an installed plugin is updated when a
release changes its version; it loads after `/reload-plugins` or at the next launch. The sentence names no release
number or issue, so it stays true once #521's releases start.

## Risks / Trade-offs

- [A bad release reaches every new session] → Accepted by the owner (#540). The fix is a revert released again,
  which reaches every session the same way.
- [No release exists yet] → Both plugins stay at `0.1.0` until #521's first release, so turning auto-update on
  changes no one's installed copy; it takes effect with that release.
- [A machine with updates turned off] → It keeps updating by hand, as today. The docs say auto-update applies to an
  installed plugin; they don't promise it on every machine.

## Migration Plan

1. Merge after plugin-settings-531 has merged and applied. CI's plan shows `.claude/settings.json` changing in troupe,
   website and claude-plugins, one change each, adding only `autoUpdate`, and no other delivered file.
2. The owner approves the apply; the App commits each target's copy to its `main`.
3. Rollback: revert the pull request; the next plan delivers the settings without `autoUpdate` to all three targets,
   and each machine falls back to the default, off.
