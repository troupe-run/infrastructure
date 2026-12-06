# Spec Delta

## MODIFIED Requirements

### Requirement: The org's active repositories are managed
Every repository in the org that isn't archived SHALL be declared here: today `troupe`, `.github`, `infrastructure`,
`website` and `claude-plugins`. Archived repositories SHALL NOT be managed.

#### Scenario: Active repositories are declared
- **WHEN** the declared repositories are compared with the org's repositories that aren't archived
- **THEN** the two lists are the same

#### Scenario: Archived repositories are left alone
- **WHEN** a plan runs
- **THEN** it reads or changes nothing in an archived repository

#### Scenario: The website keeps serving under its new name
- **WHEN** the website repository has been renamed from `troupe-run.github.io` to `website`
- **THEN** its Pages site still has the custom domain `troupe.run` with HTTPS enforced, and https://troupe.run serves
  the site

### Requirement: Discussions, issues and Actions are on only where they're used
Discussions SHALL be on in `troupe` only. Issues and Actions SHALL be off in `.github`, and on in every other managed
repository. Where a repository's setting differs from the rest, its declaration SHALL say why.

#### Scenario: Only troupe has discussions
- **WHEN** the managed repositories' settings are read from GitHub
- **THEN** `troupe` has discussions on, and `.github`, `infrastructure`, `website` and `claude-plugins` have them off

#### Scenario: Nothing can be filed in .github
- **WHEN** someone opens `.github`'s issues on GitHub
- **THEN** issues are turned off there, and no new issue can be opened

#### Scenario: The org's issue forms still reach the other repositories
- **WHEN** issues are off in `.github`, and someone opens a new issue in `infrastructure`, which has no forms of its
  own
- **THEN** GitHub offers the org's Feature, Bug and Decision forms from `.github`

#### Scenario: No workflow runs in .github
- **WHEN** `.github`'s Actions settings are read from GitHub
- **THEN** Actions is turned off, so a workflow file added there would never run

## ADDED Requirements

### Requirement: claude-plugins is licensed Apache-2.0
`claude-plugins`, the org's Claude Code plugin marketplace, SHALL be published under Apache-2.0, the licence troupe and
infrastructure use, with the licence's text in its root `LICENSE` from its first commit. It SHALL be created empty
on GitHub and adopted here, like every other managed repository, so its first plan can read it.

#### Scenario: GitHub detects claude-plugins's licence
- **WHEN** GitHub's licence API is asked for claude-plugins's licence
- **THEN** it reports `Apache-2.0`, read from `LICENSE` on `main`

#### Scenario: The first plan adopts it
- **WHEN** the plan of the change that declares claude-plugins runs, after the owner has created it
- **THEN** it imports claude-plugins's repository, labels, Actions settings, alerts and security updates, and
  creates its ruleset and milestones, rather than creating the repository
