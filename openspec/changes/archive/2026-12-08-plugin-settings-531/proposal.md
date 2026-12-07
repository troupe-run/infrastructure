# Proposal

## Why

The worker, orchestrator and discuss-decision skills now ship as plugins in the org's marketplace,
troupe-run/claude-plugins (troupe-run/claude-plugins#1): `troupe-coordination` and `troupe-decisions`. #518 rolls
them out. Its repository side, #531, turns them on in each governed repository's `.claude/settings.json`, so a session
opened there finds the marketplace and knows which plugins the repository uses. That file is delivered with the guard,
and today every target gets the same bytes, but troupe needs one plugin more than the others.

## What Changes

- **One policy names the marketplace and each repository's plugins**: `tofu/claude-plugins.json`. The marketplace is
  `troupe-run`, from the GitHub repository `troupe-run/claude-plugins`. `troupe-coordination@troupe-run` is enabled in
  troupe, infrastructure, website and claude-plugins, and `troupe-decisions@troupe-run` in troupe only.
- **Each repository's settings are generated from it.** `scripts/claude_settings.py` takes this repository's own
  `.claude/settings.json` (the guard's hooks, still edited by hand) and writes the policy's `extraKnownMarketplaces`
  and `enabledPlugins` into it, and into one copy per guard target, `tofu/claude-settings/<repository>.json`. A test
  fails while any of them differs from what the script writes, as for the Dependabot configurations.
- **The delivery sends each target its own copy.** `tofu/guard_delivery.tf` delivers
  `tofu/claude-settings/<repository>.json` as that target's `.claude/settings.json`, in place of the shared source.
  The delivery preview evaluates the same locals, so it reads the per-target copies too. A target with no generated
  copy, or a copy for a repository that isn't a target, fails the check.
- **The docs** say where a repository's plugins are declared, and that a contributor installs each enabled plugin once
  per clone (`claude plugin install <plugin>@troupe-run --scope project`): enabling one in a project's settings
  doesn't download it.

Out of scope, left to the orchestrator and the owner under #518: the workspace's `CLAUDE.md`, the private
`coordination-tooling` skill, local overrides (`.claude/troupe-coordination.local.json`), retiring the personal
skills, and the orchestrator's launch prompt. Versioned releases of the plugins are #521.

## Capabilities

### New Capabilities

- `claude-plugins`: which of the org's Claude Code plugins each governed repository enables, declared in one policy,
  and how its settings are generated from it. A change to the policy or the generated settings plans only on the
  owner's route (owner, 2026-12-08, after Claude's review).

### Modified Capabilities

- `guard-delivery`: `.claude/settings.json` is delivered from each target's generated copy, not one shared source.

## Impact

- **Delivered file:** `.claude/settings.json` changes in every guard target: troupe, website and claude-plugins. The
  plan shows one change to it per target, and no other delivered file changes.
- **This repository:** its own `.claude/settings.json` gains the marketplace and `troupe-coordination`.
- **Code:** `scripts/claude_settings.py` (new), `tofu/claude-plugins.json` (new), `tofu/claude-settings/` (new),
  `tofu/guard_delivery.tf`, `scripts/delivery_preview.py`, `scripts/guard_tests_needed.py`,
  `scripts/check-paths.toml`, `scripts/plan_route.py`, and their tests.
- **Sessions:** enabling a plugin in project settings installs nothing; Claude Code honours the entries only in a
  folder the person has trusted, and each person installs the plugin once per clone. Claude's review in CI reads user
  settings only, so it doesn't load them.
