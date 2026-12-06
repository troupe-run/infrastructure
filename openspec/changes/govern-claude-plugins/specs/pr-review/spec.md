## MODIFIED Requirements

### Requirement: Claude reviews each pull request when it's opened and updated
A pull request in troupe, infrastructure, website or claude-plugins SHALL get a review from Claude when it's opened,
reopened, or pushed to. Drafts SHALL be reviewed too. Marking a draft ready for review SHALL NOT start a review: its
head was reviewed when it was pushed. The review SHALL be posted as comments on the pull request: inline on the lines
it concerns, and one top-level summary.

#### Scenario: A pull request is opened
- **WHEN** a member opens a pull request from a branch of troupe, infrastructure, website or claude-plugins
- **THEN** a review run starts, and Claude's comments appear on the pull request once it finishes

#### Scenario: A pull request is updated
- **WHEN** a member pushes a new commit to a pull request's branch
- **THEN** a new review run starts for the new head, and a run still going for the earlier head is cancelled

#### Scenario: A draft
- **WHEN** a member opens a draft pull request
- **THEN** it's reviewed as any other pull request is

#### Scenario: A draft is marked ready
- **WHEN** a member marks a draft pull request ready for review, with no new push
- **THEN** no review run starts, and the review of its last push stands

#### Scenario: A push after it's marked ready
- **WHEN** a member pushes to a pull request after marking it ready
- **THEN** a review run starts for the new head, as for any push

### Requirement: The review App is narrow and installed on the governed repositories
The review App `troupe-run-review` SHALL have only these repository permissions: contents read and write, which
resolving a conversation needs (owner, 2026-10-28), pull requests read and write, and metadata read. It SHALL have no
organisation permissions. Its installation SHALL select repositories, and SHALL cover troupe, infrastructure, website
and claude-plugins only. Any difference SHALL be reported by the drift check or the hand-confirmed list (spec:
teams-and-access).

#### Scenario: The review App gains a permission
- **WHEN** the review App's installation gains a permission on GitHub, such as administration or workflows
- **THEN** the drift check reports the permission and exits non-zero

#### Scenario: The declared review App matches
- **WHEN** the review App has exactly the declared permissions and repository selection
- **THEN** the drift check reports no difference for it

### Requirement: The review's credentials are org secrets set by hand
The review SHALL authenticate to Claude with `CLAUDE_CODE_OAUTH_TOKEN`, and mint its GitHub token with
`REVIEW_APP_PRIVATE_KEY`. Each SHALL be an org Actions secret visible to troupe, infrastructure, website and
claude-plugins only, set by the owner from 1Password with a documented command that prints nothing. OpenTofu SHALL
NOT hold either, and `oob/README.md` SHALL record how each is made, checked by name and rotated.

#### Scenario: Checking the secret
- **WHEN** the owner lists each org secret's repositories, by name, never by value
- **THEN** exactly troupe, infrastructure, website and claude-plugins are listed

#### Scenario: A failed read sets nothing
- **WHEN** the 1Password read fails while the documented command runs
- **THEN** no secret is set or overwritten

#### Scenario: The token has expired
- **WHEN** a review run's Claude credential is refused
- **THEN** the run fails with the action's authentication error, its `claude review completed` check fails, and the
  pull request can't merge until the token is renewed and the run re-run, or the owner bypasses the rules

### Requirement: The review workflow is delivered from this repository
The review workflow's source SHALL be this repository's `.github/workflows/claude-review.yml`. It SHALL be delivered to
every repository that receives the guard, with the guard's files, listed in each one's `.github/guard-delivery.json`
and changed only at its source (spec: guard-delivery). It SHALL NOT be delivered to `.github`.

#### Scenario: The delivered workflow
- **WHEN** troupe's, website's or claude-plugins's `.github/workflows/claude-review.yml` is read after an apply
- **THEN** it has the source's content, and the repository's delivered list names it

#### Scenario: An edit in a governed repository
- **WHEN** someone changes the review workflow in troupe directly
- **THEN** the guard refuses the commit as a delivered file, and if it reaches GitHub, the next plan restores it

#### Scenario: .github
- **WHEN** the managed state is read after an apply
- **THEN** `.github` holds no review workflow

### Requirement: The review's model is a declared variable
The review SHALL run on the model named by the Actions variable `CLAUDE_REVIEW_MODEL`. OpenTofu SHALL set it on
troupe, infrastructure, website and claude-plugins from one declared value. A run where it's unset, or isn't a Claude
model name, SHALL fail before Claude starts, naming the variable.

#### Scenario: The model is changed
- **WHEN** the declared value is changed and the plan applied
- **THEN** the next review in each of the four repositories runs on the new model, with no change to the workflow

#### Scenario: The variable is unset
- **WHEN** a review runs in a repository without `CLAUDE_REVIEW_MODEL`
- **THEN** the review fails before Claude starts, naming the variable, and `claude review completed` fails

#### Scenario: The variable holds something else
- **WHEN** `CLAUDE_REVIEW_MODEL` holds a value with a space or a `--` flag
- **THEN** the review fails before Claude starts, naming the variable, and the value never reaches Claude's arguments
