# Spec Delta

## ADDED Requirements

### Requirement: The org's marketplace updates its plugins automatically
The policy SHALL turn on `autoUpdate` for the `troupe-run` marketplace, so every governed repository's settings set
`"autoUpdate": true` on that marketplace's entry in `extraKnownMarketplaces`. Claude Code then refreshes the
marketplace after a session starts and updates each installed troupe-run plugin when a release changes its version.

#### Scenario: Every repository's settings turn auto-update on
- **WHEN** the settings generated for troupe, infrastructure, website and claude-plugins are read
- **THEN** each one's `troupe-run` marketplace entry has `"autoUpdate": true`

#### Scenario: The policy turns auto-update off
- **WHEN** `tofu/claude-plugins.json` drops `autoUpdate` or sets it to `false`
- **THEN** `scripts/check.py` fails

#### Scenario: A contributor who has installed a plugin
- **WHEN** this repository's docs about the plugins are read
- **THEN** they say an installed plugin is updated after a session starts once a release changes its version, and
  that the new version loads after `/reload-plugins` or at the next launch
