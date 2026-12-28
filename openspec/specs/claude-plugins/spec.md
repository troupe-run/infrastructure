# claude-plugins Specification

## Purpose

Which of the org's Claude Code plugins each governed repository enables, declared in one policy, and how each
repository's Claude Code settings are generated from that policy and the guard's hooks.

## Requirements

### Requirement: One policy declares the marketplace and each repository's plugins
The org's plugin marketplace and the plugins each governed repository enables SHALL be declared in one place. The
marketplace SHALL be named `troupe-run` and sourced from the GitHub repository `troupe-run/claude-plugins`. Every
governed repository SHALL have an entry, and each enabled plugin SHALL be named `<plugin>@troupe-run`.

#### Scenario: Each repository's plugins
- **WHEN** the policy is read
- **THEN** `troupe-coordination` and `troupe-rules` are enabled for troupe, infrastructure, website and
  claude-plugins, and `troupe-decisions` for troupe only

#### Scenario: A plugin from another marketplace
- **WHEN** the policy enables a plugin named for a marketplace other than `troupe-run`
- **THEN** `scripts/check.py` fails, naming the repository and the plugin

#### Scenario: A guard target with no entry
- **WHEN** a repository is a guard target and the policy has no entry for it
- **THEN** `scripts/check.py` fails, naming the repository

#### Scenario: An entry for a repository that isn't governed
- **WHEN** the policy has an entry for a repository that is neither this one nor a guard target
- **THEN** `scripts/check.py` fails, naming the repository

### Requirement: Each repository's Claude settings are generated from the policy
Each governed repository's `.claude/settings.json` SHALL hold the guard's hooks from this repository's own
`.claude/settings.json`, and exactly the policy's marketplace (`extraKnownMarketplaces`) and that repository's
plugins (`enabledPlugins`). The check SHALL fail while any generated settings differ from what the policy and the
hooks produce, naming the file and the command that regenerates it.

#### Scenario: troupe's settings
- **WHEN** the settings generated for troupe are read
- **THEN** they hold the guard's hooks, the `troupe-run` marketplace from `troupe-run/claude-plugins`, and
  `troupe-coordination@troupe-run`, `troupe-decisions@troupe-run` and `troupe-rules@troupe-run` enabled, and nothing
  else enabled

#### Scenario: website's and claude-plugins' settings
- **WHEN** the settings generated for website or claude-plugins are read
- **THEN** they hold the guard's hooks, the `troupe-run` marketplace, and `troupe-coordination@troupe-run` and
  `troupe-rules@troupe-run` enabled, and nothing else enabled

#### Scenario: This repository's own settings
- **WHEN** this repository's `.claude/settings.json` is read
- **THEN** it holds the guard's hooks, the `troupe-run` marketplace, and `troupe-coordination@troupe-run` and
  `troupe-rules@troupe-run` enabled, and nothing else enabled

#### Scenario: A hook changed without regenerating
- **WHEN** a hook in this repository's `.claude/settings.json` changes and a target's generated settings don't
- **THEN** `scripts/check.py` fails, naming that target's file and the command that regenerates it

#### Scenario: A plugin enabled by hand
- **WHEN** a generated settings file enables a plugin that the policy doesn't give its repository
- **THEN** `scripts/check.py` fails, naming the file

### Requirement: Enabling a plugin installs nothing
The settings SHALL only declare the marketplace and enable plugins. They SHALL NOT install a plugin, run a command to
fetch one, or change the guard's hooks. This repository's docs SHALL say how to install an enabled plugin once
per clone.

#### Scenario: A contributor who hasn't installed the plugin
- **WHEN** a contributor opens a session in troupe without having installed `troupe-coordination`
- **THEN** the guard's hooks run as before, and the docs name the command that installs the plugin

### Requirement: The settings' sources plan only on the owner's route
A pull request SHALL plan only after the owner's approval when it changes a target's generated settings
(`tofu/claude-settings/`) or the plugin policy (`tofu/claude-plugins.json`), though they are data under `tofu/`: they
are delivered to other repositories and run there (spec: pr-plan-routes, member route). The plan's summary SHALL name each
such file.

#### Scenario: A member changes a target's generated settings
- **WHEN** a member's pull request changes only `tofu/claude-settings/troupe.json` and `tofu/dns.json`
- **THEN** its plan waits for the owner's approval, and the summary names `tofu/claude-settings/troupe.json` as the
  source of a delivered file

#### Scenario: A member changes the plugin policy
- **WHEN** a member's pull request changes `tofu/claude-plugins.json`
- **THEN** its plan waits for the owner's approval, and the summary names it

#### Scenario: Other data still takes the member route
- **WHEN** a member's pull request changes only `tofu/dns.json`
- **THEN** its plan is posted without the owner approving anything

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

### Requirement: The policy names the plugins every governed repository enables
The policy SHALL list the plugins that every governed repository must enable, by bare name, and SHALL list
`troupe-rules` there: its rule files are the only copy of the org's working rules. The check SHALL fail while a
governed repository's entry leaves a required plugin out, naming the repository and the plugin. A policy key the
check doesn't know SHALL be an error, not ignored.

#### Scenario: Every repository enables the org's rules
- **WHEN** the policy is read
- **THEN** `troupe-rules` is a required plugin, and every governed repository's entry lists it

#### Scenario: A repository that leaves a required plugin out
- **WHEN** a governed repository's entry doesn't list `troupe-rules`
- **THEN** `scripts/check.py` fails, naming the repository and `troupe-rules`

#### Scenario: A required plugin named for a marketplace
- **WHEN** the required list names a plugin with `@` in it, such as `troupe-rules@troupe-run`
- **THEN** `scripts/check.py` fails, saying to list the bare name

#### Scenario: A misspelt policy key
- **WHEN** the policy has a top-level key other than `marketplace`, `repositories` and `required`, such as `requried`
- **THEN** `scripts/check.py` fails, naming the key
