# Proposal

## Why

troupe-run/claude-plugins#27 added `troupe-rules`, released as v0.2.0. Its `SessionStart` hook puts the org's four
working rules in context at every session start, including after `/clear` and compaction. Its rule files are the only
copy of those rules, so they reach a session only where the plugin is enabled. Each governed repository's
`.claude/settings.json` is generated and delivered from here, so no repository can enable it itself, and today none
does (#684).

## What Changes

- `tofu/claude-plugins.json` enables `troupe-rules` for troupe, infrastructure, website and claude-plugins, next to
  the plugins each one already enables.
- The policy gains a `required` list, naming the plugins every governed repository must enable. It starts as
  `["troupe-rules"]`. The check fails when a repository's entry leaves a required plugin out, so a guard target added
  later can't go without the org's rules.
- The policy's unknown top-level keys become an error too, so a misspelt `required` can't pass as "nothing required".
- `scripts/claude_settings.py` regenerates this repository's `.claude/settings.json` and
  `tofu/claude-settings/{troupe,website,claude-plugins}.json`.
- `docs/claude-plugins.md` names `troupe-rules` among each repository's plugins, says it's required, and gives its
  install command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `claude-plugins`: the scenarios that list each repository's plugins now include `troupe-rules`, and a new
  requirement says the policy names the plugins every governed repository must enable, and the check fails when one
  doesn't.

## Impact

- **Files**: `tofu/claude-plugins.json`, `.claude/settings.json`, `tofu/claude-settings/troupe.json`,
  `tofu/claude-settings/website.json`, `tofu/claude-settings/claude-plugins.json`, `scripts/claude_settings.py`, its
  tests, `scripts/tests/test_delivery_preview.py`, `docs/claude-plugins.md`.
- **Delivered file, every target in `guard_targets`**: `.claude/settings.json` changes in **troupe**, **website** and
  **claude-plugins**. The plan should show one in-place update of `github_repository_file.guard` per target for that
  path, and nothing else. This repository's own copy changes on merge.
- **Owner's route**: the change touches `tofu/claude-plugins.json` and `tofu/claude-settings/`, so its plan waits for
  the owner's approval (spec: claude-plugins, "The settings' sources plan only on the owner's route").
- **Contributors**: Claude Code doesn't install a plugin because the project enables it. Each clone runs
  `claude plugin install troupe-rules@troupe-run --scope project` once before the rules load.
