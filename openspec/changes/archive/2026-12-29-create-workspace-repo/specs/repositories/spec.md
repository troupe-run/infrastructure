# Spec Delta

## MODIFIED Requirements

### Requirement: The org's active repositories are managed
Every repository in the org that isn't archived SHALL be declared here: today `troupe`, `.github`, `infrastructure`,
`website`, `claude-plugins` and `workspace`. Archived repositories SHALL NOT be managed.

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
Discussions SHALL be on in `troupe` only. Issues SHALL be off in `.github`, and on in every other managed repository.
Actions SHALL be off in `.github` and `workspace`, which run no workflow, and on in every other managed repository.
Where a repository's setting differs from the rest, its declaration SHALL say why.

#### Scenario: Only troupe has discussions
- **WHEN** the managed repositories' settings are read from GitHub
- **THEN** `troupe` has discussions on, and every other managed repository has them off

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

#### Scenario: No workflow runs in workspace
- **WHEN** `workspace`'s Actions settings are read from GitHub
- **THEN** Actions is turned off, so a workflow file added there would never run

## ADDED Requirements

### Requirement: A repository OpenTofu creates is protected by a second change
A repository that OpenTofu creates SHALL first be declared with no ruleset on `main`, so its first commit can be
pushed, and protected by a later change. Until then it's unprotected, and `scripts/check.py` SHALL fail if a list that
needs it to exist names it: the milestones, the out-of-band records or a workflow's App-token step. Once it's
protected, `scripts/check.py` SHALL fail for each of those lists that leaves it out.

#### Scenario: An unprotected repository named too early
- **WHEN** a repository is declared with no ruleset on `main`, and an App-token step that lists the managed
  repositories names it
- **THEN** `scripts/check.py` fails, before a plan asks GitHub for a token it would refuse

#### Scenario: A repository is protected and a list is forgotten
- **WHEN** a change gives an unprotected repository its ruleset and doesn't add it to the milestones
- **THEN** `scripts/check.py` fails, naming the repository and the file to add it to

#### Scenario: The plan that creates a repository
- **WHEN** a pull request declares a repository that doesn't exist on GitHub, with no ruleset on `main`
- **THEN** its plan succeeds, and shows the repository being created rather than imported

### Requirement: Every plan reports an unprotected repository
While a managed repository has no ruleset on `main`, each plan SHALL warn, naming the repository. The warning SHALL
NOT stop the plan or its apply.

#### Scenario: The second change hasn't landed
- **WHEN** the daily plan of `main` runs while `workspace` is declared with no ruleset
- **THEN** the run has a warning that names `workspace` and says its `main` isn't protected

#### Scenario: Every repository is protected
- **WHEN** a plan runs and every managed repository has a ruleset on `main`
- **THEN** it gives no such warning

### Requirement: workspace receives no delivered file
`workspace` SHALL receive nothing this repository delivers: not the guard, its workflows or skills, and no Dependabot
configuration (owner, 2026-12-28). `scripts/check.py` SHALL fail when a declaration would deliver a file to it.

#### Scenario: workspace is made a guard target
- **WHEN** a change adds `workspace` to the repositories that receive the guard
- **THEN** `scripts/check.py` fails, saying that workspace receives nothing

#### Scenario: workspace is given a Dependabot configuration
- **WHEN** a change gives `workspace` a Dependabot ecosystem or a generated configuration
- **THEN** `scripts/check.py` fails, saying that workspace receives nothing
