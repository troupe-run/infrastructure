## RENAMED Requirements

- FROM: `### Requirement: The release App is narrow and installed on troupe only`
- TO: `### Requirement: The release App is narrow and installed where releases run`

- FROM: `### Requirement: The release App never bypasses protect main`
- TO: `### Requirement: The release App never bypasses a main ruleset`

## ADDED Requirements

### Requirement: claude-plugins' release branches pass the guard's branch rule
Because claude-plugins' ruleset reserves `release-please--*` branches to the release App, the guard's GitHub check
SHALL exempt them from the branch-change rule there, as it does in troupe (spec: development-workflow, "A release
branch passes the branch rule where GitHub reserves its name"). A fork's branch of that name SHALL NOT be exempt.

#### Scenario: A release pull request in claude-plugins
- **WHEN** a push or pull request in `troupe-run/claude-plugins` is checked for `release-please--branches--main`, whose
  only commit is `chore: release main`
- **THEN** the GitHub check passes

#### Scenario: A release branch from a fork into claude-plugins
- **WHEN** a pull request into `troupe-run/claude-plugins` comes from a fork's `release-please--branches--main`
- **THEN** the GitHub check fails on the branch-change rule

## MODIFIED Requirements

### Requirement: The release App is narrow and installed where releases run
The release App `troupe-run-release` SHALL have only these repository permissions: contents, pull requests and issues
read/write, and metadata read. It SHALL have no organisation permissions. Its installation SHALL select repositories,
and SHALL cover `troupe-run/troupe` and `troupe-run/claude-plugins` only. Any difference SHALL be reported by the
drift check or the hand-confirmed list (spec: teams-and-access).

#### Scenario: The release App gains a permission
- **WHEN** the release App's installation gains a permission on GitHub, such as administration, without the
  declaration changing
- **THEN** the drift check reports the permission and exits non-zero

#### Scenario: The release App is switched to all repositories
- **WHEN** the release App's installation is changed to all repositories
- **THEN** the drift check reports it and exits non-zero

#### Scenario: The declared release App matches
- **WHEN** the release App has exactly the declared permissions and selected repositories
- **THEN** the drift check reports no difference for it

#### Scenario: The hand-confirmed list names both repositories
- **WHEN** someone reads which repositories `troupe-run-release` is installed on
- **THEN** the list names troupe and claude-plugins, each with the date the owner confirmed it

### Requirement: The release key is readable from main only
troupe and claude-plugins SHALL each have an environment named `release` whose deployment branches are limited to
`main`, and which no admin can bypass. The App's private key SHALL be held only as that environment's secret
`RELEASE_APP_PRIVATE_KEY`, so a workflow run on any other branch can't read it.

#### Scenario: A run on another branch asks for the environment
- **WHEN** a workflow run on a branch other than `main`, in troupe or claude-plugins, uses the `release` environment
- **THEN** GitHub refuses the deployment, and the run gets no secret from it

#### Scenario: The branch policy is changed by hand
- **WHEN** someone widens either `release` environment's deployment branches, or allows admins to bypass them, on
  GitHub
- **THEN** the next plan shows the change being reverted

#### Scenario: Removing or weakening the declaration fails the check
- **WHEN** a change deletes either `release` environment's declaration, lets it deploy from a branch other than
  `main`, or lets admins bypass it
- **THEN** `scripts/check.py` fails, naming the environment and what changed, before any plan is made

### Requirement: The release key's value never passes through this repository
OpenTofu SHALL NOT hold or set the value of `RELEASE_APP_PRIVATE_KEY`. The owner SHALL set it from the password
manager with a documented command that prints nothing. Checking that it's set SHALL read its name only.

#### Scenario: The key is set
- **WHEN** the owner has run the documented command for troupe and for claude-plugins
- **THEN** listing each repository's `release` environment secrets shows `RELEASE_APP_PRIVATE_KEY` by name, and no
  value appears in the repository, the state, a plan or a log

#### Scenario: A plan runs
- **WHEN** a plan runs with the release declarations in place
- **THEN** it neither creates, changes nor deletes `RELEASE_APP_PRIVATE_KEY` in either repository

### Requirement: The release App's client ID is declared as a repository variable
troupe and claude-plugins SHALL each have the repository variable `RELEASE_APP_CLIENT_ID`, holding the release App's
client ID, declared once in this repository. A different value on GitHub, or the variable's removal, SHALL show in
the next plan.

#### Scenario: The variable is changed by hand
- **WHEN** someone changes `RELEASE_APP_CLIENT_ID` on troupe or claude-plugins on GitHub
- **THEN** the next plan shows it changing back to the declared client ID

#### Scenario: The variable is deleted by hand
- **WHEN** someone deletes `RELEASE_APP_CLIENT_ID` from troupe or claude-plugins
- **THEN** the next plan shows it being created with the declared client ID

### Requirement: The release App never bypasses a main ruleset
The release App SHALL NOT be a bypass actor on any ruleset that protects `main`. Its changes SHALL reach `main` in
troupe and claude-plugins only through a pull request that passes that repository's required checks. The only
rulesets it bypasses are the ones that reserve its own release branches.

#### Scenario: troupe's ruleset after the change
- **WHEN** a plan runs with the release declarations in place
- **THEN** troupe's "protect main" ruleset's bypass actors are unchanged: the org admins on pull requests, and the
  infrastructure App

#### Scenario: claude-plugins' ruleset after the change
- **WHEN** a plan runs with claude-plugins' release declarations in place
- **THEN** claude-plugins' `main` ruleset gains no bypass actor

### Requirement: Only the release App creates or updates release branches
troupe and claude-plugins SHALL each have a ruleset that refuses the creation and update of any `release-please--*`
branch to everyone but the release App, with no bypass for org owners. It SHALL NOT refuse the release App's
force-push, because release-please rewrites its branch as `main` moves. It SHALL NOT refuse deletion, so GitHub's
delete-on-merge removes the branch once its pull request merges. A change to it on GitHub SHALL show in the next plan.

#### Scenario: An owner creates a release branch
- **WHEN** an org owner pushes a new branch named `release-please--anything` to troupe or claude-plugins
- **THEN** GitHub refuses the push

#### Scenario: An owner writes to a release branch
- **WHEN** an org owner pushes or force-pushes to an existing `release-please--*` branch on troupe or claude-plugins
- **THEN** GitHub refuses it, and the branch is unchanged

#### Scenario: The release App writes its branch
- **WHEN** the release App creates, updates or force-updates a `release-please--*` branch on troupe or claude-plugins
- **THEN** GitHub allows it

#### Scenario: A merged release pull request
- **WHEN** a pull request from a `release-please--*` branch on troupe or claude-plugins is merged, with
  delete-on-merge on
- **THEN** GitHub deletes the branch, and only the release App can create it again

#### Scenario: Other branches are unaffected
- **WHEN** anyone with write access pushes a branch with any other name, such as one named after an OpenSpec change
- **THEN** this ruleset doesn't refuse it

#### Scenario: The ruleset is changed by hand
- **WHEN** someone disables either ruleset, or adds a bypass actor to it, on GitHub
- **THEN** the next plan shows the change, and applying it restores the declared ruleset
