## ADDED Requirements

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
