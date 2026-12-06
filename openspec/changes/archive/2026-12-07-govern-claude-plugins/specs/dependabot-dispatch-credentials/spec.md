## MODIFIED Requirements

### Requirement: The dispatch key is readable from main only
troupe-run/troupe, troupe-run/website and troupe-run/claude-plugins SHALL each have an environment named
`dependabot-dispatch` whose deployment branches are limited to `main`, and which no admin can bypass. The App's
private key SHALL be held only as those environments' secret `DISPATCH_APP_PRIVATE_KEY`, so a run on any other
branch, or in another repository, can't read it.

#### Scenario: A run on another branch asks for the environment
- **WHEN** a workflow run in troupe, website or claude-plugins on a branch other than `main` uses the
  `dependabot-dispatch` environment
- **THEN** GitHub refuses the deployment, and the run gets no secret from it

#### Scenario: A Dependabot pull request's workflows
- **WHEN** a workflow runs on a Dependabot pull request's `pull_request` or `push` event in troupe, website or
  claude-plugins
- **THEN** it can't read `DISPATCH_APP_PRIVATE_KEY`

#### Scenario: The branch policy is changed by hand
- **WHEN** someone widens any `dependabot-dispatch` environment's deployment branches, or allows admins to bypass
  them, on GitHub
- **THEN** the next plan shows the change being reverted

#### Scenario: Removing or weakening the declaration fails the check
- **WHEN** a change deletes any `dependabot-dispatch` environment's declaration, lets it deploy from a branch other
  than `main`, or lets admins bypass it
- **THEN** `scripts/check.py` fails, naming the repository, the environment and what changed, before any plan is made

### Requirement: The dispatch App's client ID is declared as a repository variable
troupe-run/troupe, troupe-run/website and troupe-run/claude-plugins SHALL each have the repository variable
`DISPATCH_APP_CLIENT_ID`, holding the dispatch App's client ID, declared once in this repository. A different value on
GitHub, or the variable's removal, SHALL show in the next plan.

#### Scenario: The variable is changed by hand
- **WHEN** someone changes `DISPATCH_APP_CLIENT_ID` on troupe, website or claude-plugins on GitHub
- **THEN** the next plan shows it changing back to the declared client ID

#### Scenario: The variable is deleted by hand
- **WHEN** someone deletes `DISPATCH_APP_CLIENT_ID` from troupe, website or claude-plugins
- **THEN** the next plan shows it being created with the declared client ID
