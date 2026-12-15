## ADDED Requirements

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
- **WHEN** the guard names `openspec` as pending and a repository has `.agents/skills/openspec/` with no link
- **THEN** the check passes, and says the link is pending
