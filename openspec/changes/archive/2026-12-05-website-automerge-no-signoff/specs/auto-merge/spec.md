## RENAMED Requirements

- FROM: `### Requirement: Every commit is signed off and the change is archived`
- TO: `### Requirement: Every commit is signed off where DCO is required, and the change is archived`

## MODIFIED Requirements

### Requirement: Every commit is signed off where DCO is required, and the change is archived
A pull request SHALL qualify only when, in a repository whose `main` rules on GitHub require a check named `DCO`, every
commit it adds carries a `Signed-off-by:` trailer, and its head has no change left under `openspec/changes/` outside
`archive/` with the head branch's name. In a repository whose `main` rules don't require `DCO`, a commit SHALL need no
trailer. Rules that can't be read SHALL fail the condition.

#### Scenario: A commit without sign-off in website
- **WHEN** one commit of a website pull request has no `Signed-off-by:` trailer, and website's `main` rules don't
  require `DCO`
- **THEN** the condition holds, and the pull request can be queued if every other condition holds

#### Scenario: A commit without sign-off in troupe
- **WHEN** one commit of a troupe pull request has no `Signed-off-by:` trailer, and troupe's `main` rules require
  `DCO`
- **THEN** it isn't queued

#### Scenario: A commit without sign-off in infrastructure
- **WHEN** one commit of an infrastructure pull request has no `Signed-off-by:` trailer, and infrastructure's `main`
  rules require `DCO`
- **THEN** it isn't queued

#### Scenario: DCO becomes required
- **WHEN** an apply adds `DCO` to a repository's required checks
- **THEN** its pull requests need a `Signed-off-by:` trailer on every commit from the next run, with no other setting
  changed

#### Scenario: The rules can't be read
- **WHEN** GitHub doesn't return a repository's `main` rules, or returns them in a shape that can't be read
- **THEN** the pull request isn't queued, and its verdict records the error

#### Scenario: The change isn't archived
- **WHEN** `openspec/changes/<branch>/` still exists at the head
- **THEN** it isn't queued

### Requirement: On the Dependabot path every commit is Dependabot's and GitHub-signed
On the Dependabot path, a pull request SHALL qualify only when every commit it adds is authored by Dependabot's
account, committed by GitHub, and verified by GitHub as signed, and, where its repository's `main` rules require
`DCO`, carries a `Signed-off-by:` trailer. This replaces "every commit is a person's" on that path only. A commit whose
author, committer or verification can't be read SHALL fail the condition.

#### Scenario: Dependabot's own commit
- **WHEN** the only commit is authored by `dependabot[bot]`, committed by GitHub, verified and signed off
- **THEN** the condition holds

#### Scenario: Dependabot's commit without sign-off in website
- **WHEN** a website Dependabot pull request's only commit is Dependabot's, committed by GitHub and verified, but has
  no `Signed-off-by:` trailer
- **THEN** the condition holds

#### Scenario: Dependabot's commit without sign-off in troupe
- **WHEN** a troupe Dependabot pull request's only commit is Dependabot's, committed by GitHub and verified, but has
  no `Signed-off-by:` trailer
- **THEN** it isn't queued

#### Scenario: A person's commit on Dependabot's branch
- **WHEN** the owner pushes a commit of their own onto a Dependabot pull request's branch
- **THEN** it isn't queued

#### Scenario: An unverified commit
- **WHEN** a commit claims Dependabot as its author but GitHub doesn't verify its signature
- **THEN** it isn't queued
