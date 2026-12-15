## ADDED Requirements

### Requirement: OpenSpec's skills are delivered with the guard's files
The regular files OpenSpec generates under `.agents/skills/` SHALL be among the guard's delivered files: each skill's
`SKILL.md` and `references/`, and `.openspec-target`. They SHALL be delivered from this repository's copy, generated
at the version `guard.yml` pins. Each target's `openspec/config.yaml` and `.claude/skills/` links SHALL NOT be
delivered: the config is its own, and the links are symlinks, which a delivery can't write.

#### Scenario: A move of the pin regenerates once
- **WHEN** the pin moves and this repository's skills are regenerated at the new version
- **THEN** the plan delivers the changed skill files to troupe, website and claude-plugins, and their delivered lists
  name them

#### Scenario: A target's links and config stay its own
- **WHEN** website's `.claude/skills/openspec-propose` link or its `openspec/config.yaml` differs from this repository's
- **THEN** no plan shows a change to it

#### Scenario: Skill files a target already holds are adopted
- **WHEN** the skills first join the delivered files, and troupe already holds
  `.agents/skills/openspec-propose/SKILL.md` but not the router's `.agents/skills/openspec/SKILL.md`
- **THEN** the plan imports the first and updates it in place, and creates the second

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

## MODIFIED Requirements

### Requirement: Delivered files say where they come from
Each delivered file that can hold a comment SHALL carry a note naming this repository as its source and saying to
change it there, except the files OpenSpec generates, which SHALL stay exactly as OpenSpec writes them. Each governed
repository SHALL hold a delivered list of the files that are delivered to it.

#### Scenario: A delivered script names its source
- **WHEN** someone opens `scripts/guard.py` in `troupe`
- **THEN** its opening lines say it is delivered from `troupe-run/infrastructure` and is changed there

#### Scenario: A delivered skill is as OpenSpec wrote it
- **WHEN** someone opens `.agents/skills/openspec-propose/SKILL.md` in `troupe`
- **THEN** it holds no note, and regenerating it at the pinned version here reproduces it exactly

#### Scenario: The delivered files are listed
- **WHEN** a governed repository's delivered list is read
- **THEN** it names every file delivered to that repository, including itself
