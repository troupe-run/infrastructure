## MODIFIED Requirements

### Requirement: Every skill has its link from .claude/skills
The guard's GitHub check SHALL fail, under `skill-links`, when a skill folder in `.agents/skills/` at the head commit
has no `.claude/skills/<name>` in the same tree that is a symlink to exactly `../../.agents/skills/<name>`. It SHALL
name each skill at fault, what it found, and the fix. A skill the guard names as pending MAY lack its link, and SHALL
still fail with a wrong one. It's checked only on GitHub, so it isn't overridable.

#### Scenario: A skill without its link
- **WHEN** a push leaves `.agents/skills/openspec-propose/SKILL.md` with no `.claude/skills/openspec-propose`
- **THEN** the `guard` check fails under `skill-links`, naming `openspec-propose`, that the link is missing, and the
  link to add

#### Scenario: A link that points elsewhere
- **WHEN** `.claude/skills/openspec-explore` is a symlink to `../../.agents/skills/openspec-propose`
- **THEN** the check fails naming `openspec-explore` and the target it found

#### Scenario: A link that isn't a symlink
- **WHEN** `.claude/skills/openspec-explore` is a regular file holding `../../.agents/skills/openspec-explore`
- **THEN** the check fails naming `openspec-explore` and saying it isn't a symlink

#### Scenario: A pending skill's link not added yet
- **WHEN** the guard names a skill as pending and a repository has its folder in `.agents/skills/` with no link
- **THEN** the check passes, and says the link is pending

#### Scenario: The router's link is required
- **WHEN** a repository has `.agents/skills/openspec/SKILL.md` and no `.claude/skills/openspec`
- **THEN** the check fails naming `openspec`, as for any other skill: the guard names no skill as pending

## ADDED Requirements

### Requirement: OpenSpec keeps its skills in the repository
In a repository with an `openspec/` root at the head commit, the guard's GitHub check SHALL fail, under
`skills-scope`, unless `openspec/config.yaml` there sets the top-level `skillsScope` exactly once, to `project`. It
SHALL name the file, what it found (no file, no setting, more than one, or the value), and the fix:
`skillsScope: project` as a top-level line. A repository with no `openspec/` root passes. It's checked only on GitHub,
so it isn't overridable.

#### Scenario: The setting is there
- **WHEN** `openspec/config.yaml` has the line `skillsScope: project`
- **THEN** `skills-scope` passes

#### Scenario: The setting is missing
- **WHEN** `openspec/config.yaml` has no top-level `skillsScope`
- **THEN** the check fails under `skills-scope`, naming `openspec/config.yaml`, that the setting is missing, and the
  line to add

#### Scenario: Another scope
- **WHEN** `openspec/config.yaml` says `skillsScope: global`
- **THEN** the check fails naming the file, the value `global`, and `skillsScope: project` as the fix

#### Scenario: The setting twice
- **WHEN** `openspec/config.yaml` sets the top-level `skillsScope` on two lines
- **THEN** the check fails naming the file and that it's set more than once, even when both say `project`

#### Scenario: No config file
- **WHEN** a repository has `openspec/` but no `openspec/config.yaml`
- **THEN** the check fails naming the missing file

#### Scenario: Not an OpenSpec repository
- **WHEN** the head commit has no `openspec/` folder
- **THEN** `skills-scope` passes
