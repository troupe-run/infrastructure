# Spec Delta

## ADDED Requirements

### Requirement: Each target's Claude settings are delivered from its own generated copy
`.claude/settings.json` SHALL be delivered to each guard target from the copy generated for that target (spec:
claude-plugins), not from this repository's own file. Every other delivered file SHALL keep one source shared by
every target. The delivery preview SHALL write the same per-target copy the apply delivers.

#### Scenario: troupe and website receive different settings
- **WHEN** the delivery's locals are evaluated
- **THEN** troupe's `.claude/settings.json` is troupe's generated copy, which enables `troupe-decisions@troupe-run`,
  and website's is website's, which doesn't

#### Scenario: A changed policy reaches only the targets it changes
- **WHEN** a pull request enables a plugin for website alone and regenerates the settings
- **THEN** the delivery changes website's `.claude/settings.json` and no other target's, and the preview runs only
  website's checks

#### Scenario: A target with no generated copy
- **WHEN** a repository is added to the guard's targets with no generated settings
- **THEN** evaluating the delivery fails, naming the missing file, before any plan can deliver it
