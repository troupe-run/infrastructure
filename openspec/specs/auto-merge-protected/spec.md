# auto-merge-protected Specification

## Purpose

The safe-PR rule's protected paths: which files a pull request may not change, or delete, and still be queued for
auto-merge without the owner, in each repository; how a repository lifts its own entries with an unprotected list;
and how that list is checked against what the repository delivers and runs.

## Requirements

### Requirement: Nothing protected changes
A pull request SHALL qualify only when no changed path matches its repository's protected list and it deletes no
component. Deleting any `pyproject.toml`, any `package.json`, or any `openspec/specs/*/spec.md` SHALL count as
deleting a component. Every path in the repository's `.github/guard-delivery.json` SHALL be protected.

#### Scenario: A workflow
- **WHEN** a website pull request changes `.github/workflows/deploy.yml`
- **THEN** it isn't queued

#### Scenario: Masking code
- **WHEN** a troupe pull request changes `packages/troupe/src/troupe/core/masking.py`
- **THEN** it isn't queued

#### Scenario: A deleted plugin
- **WHEN** a troupe pull request deletes `plugins/runner-foo/pyproject.toml` with the rest of that plugin
- **THEN** it isn't queued

#### Scenario: The rule's own files
- **WHEN** an infrastructure pull request changes `auto-merge.toml`, `scripts/auto_merge.py` or `oob/`
- **THEN** it isn't queued

### Requirement: claude-plugins protects what its plugins run and what its check trusts
In claude-plugins, auto-merge SHALL treat as protected, besides the defaults: `scripts/**`, the check and its tests;
`.claude-plugin/**`, the catalogue that says where each plugin is fetched from; and any plugin's hooks (`**/hooks/**`)
and MCP servers (`**/.mcp.json`), which run commands on every machine that enables the plugin. A skill's Markdown
SHALL NOT be protected by this (owner, 2026-12-06).

#### Scenario: A change to the catalogue
- **WHEN** a qualifying claude-plugins pull request changes `.claude-plugin/marketplace.json`
- **THEN** it isn't queued

#### Scenario: A plugin's hook
- **WHEN** a claude-plugins pull request adds `plugins/x/hooks/hooks.json`
- **THEN** it isn't queued

#### Scenario: A skill's text
- **WHEN** a claude-plugins pull request changes only a skill's `SKILL.md` and passes every other condition
- **THEN** auto-merge queues it

### Requirement: Release configuration is protected where release-please runs
In each repository that releases with release-please (troupe and claude-plugins), a pull request that changes
`release-please-config.json` or `.release-please-manifest.json` SHALL NOT be queued, because they decide what is
released and at which version.

#### Scenario: claude-plugins' release config
- **WHEN** a claude-plugins pull request changes `release-please-config.json`
- **THEN** it isn't queued

#### Scenario: claude-plugins' release manifest
- **WHEN** a claude-plugins pull request changes `.release-please-manifest.json`
- **THEN** it isn't queued

#### Scenario: troupe's release config
- **WHEN** a troupe pull request changes `release-please-config.json` or `.release-please-manifest.json`
- **THEN** it isn't queued

### Requirement: A repository's unprotected list lifts only its own entries
A path that matches a repository's `unprotected` list SHALL NOT be protected by that repository's own `protected`
entries. It SHALL still be protected by any default entry, and by the repository's delivered list. A path under a
repository's protected entry that no `unprotected` entry names SHALL stay protected, so a new file is protected until
a pull request the owner merges lists it (owner, 2026-12-17, #587: fail closed).

#### Scenario: An unprotected script
- **WHEN** an infrastructure pull request changes only `scripts/mutation_locator_check.py` and passes every other
  condition
- **THEN** auto-merge queues it

#### Scenario: A test of a protected script
- **WHEN** an infrastructure pull request changes only `scripts/tests/test_auto_merge.py` and passes every other
  condition
- **THEN** auto-merge queues it

#### Scenario: A new script
- **WHEN** an infrastructure pull request adds `scripts/new_helper.py`, which no `unprotected` entry names
- **THEN** it isn't queued

#### Scenario: A default entry still protects
- **WHEN** a repository's `unprotected` list matches `scripts/guard.py` through a pattern, and a pull request changes
  that file
- **THEN** it isn't queued, because a default entry protects it

### Requirement: infrastructure protects the scripts that hold credentials, deliver or write
In infrastructure, every file under `scripts/` SHALL be protected except tests and the files that read no secret, run
in no workflow, aren't delivered to another repository and aren't imported by a protected script. Today these are
`scripts/tests/**`, `claude_settings.py`, `dependabot_config.py`, `generated_files.py`, `mutation_locator_check.py` and
`watched-schedules.json` (owner, 2026-12-17, #587). `docs/protected-scripts.md` SHALL give each file's reason.

#### Scenario: A delivered OpenSpec skill
- **WHEN** an infrastructure pull request changes `.agents/skills/openspec-propose/SKILL.md`, which
  `tofu/guard_delivery.tf` delivers
- **THEN** it isn't queued

#### Scenario: A script that runs with the merge App's key
- **WHEN** an infrastructure pull request changes `scripts/auto_merge_git.py`
- **THEN** it isn't queued

#### Scenario: A delivered script
- **WHEN** an infrastructure pull request changes `scripts/mutation_report.py`
- **THEN** it isn't queued

#### Scenario: A script beside the plan's secrets
- **WHEN** an infrastructure pull request changes `scripts/plan_checks.py`
- **THEN** it isn't queued

### Requirement: The unprotected list is checked against the repository
infrastructure's check SHALL fail when any file `tofu/guard_delivery.tf` delivers isn't protected there; when any of
its `unprotected` files is run by a workflow or imported by a protected script; when an `unprotected` entry lifts no file in the repository; and when a
file in `scripts/` is missing from `docs/protected-scripts.md` or the doc names a file that doesn't exist.

#### Scenario: A newly delivered file no entry names
- **WHEN** `tofu/guard_delivery.tf` starts delivering `.agents/new/SKILL.md` and no protected entry names it
- **THEN** the check fails, naming the file

#### Scenario: An unprotected script starts running in a workflow
- **WHEN** a workflow starts running `scripts/generated_files.py` while it is unprotected
- **THEN** the check fails, naming the file and the workflow

#### Scenario: A protected script starts importing an unprotected one
- **WHEN** `scripts/check.py` imports `claude_settings`
- **THEN** the check fails, naming both

#### Scenario: A new script without a reason
- **WHEN** a pull request adds `scripts/new_helper.py` and `docs/protected-scripts.md` doesn't name it
- **THEN** the check fails, naming the file

### Requirement: What steers Claude's review is protected
In every governed repository, a pull request SHALL NOT be queued when it changes a file that, once merged, changes
what Claude's review of later pull requests reads or how its session runs: any `.gitattributes`, at the root or
nested, and every path the review restores from the base branch before it starts, `CLAUDE.md` included (owner,
2026-12-23, #603).

#### Scenario: Marking a file generated
- **WHEN** a troupe pull request changes the root `.gitattributes`
- **THEN** it isn't queued

#### Scenario: A nested attributes file
- **WHEN** a website pull request adds `src/.gitattributes`
- **THEN** it isn't queued

#### Scenario: The review's instructions
- **WHEN** a pull request in any governed repository changes only `CLAUDE.md`
- **THEN** it isn't queued

#### Scenario: The review session's search and tools
- **WHEN** a pull request adds `.ripgreprc` or a root `.mcp.json`
- **THEN** it isn't queued

#### Scenario: A newly restored path
- **WHEN** the review workflow starts restoring a path from the base branch and `auto-merge.toml` doesn't protect it in
  every governed repository
- **THEN** infrastructure's check fails, naming the path
