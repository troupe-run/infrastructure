## RENAMED Requirements

- FROM: `### Requirement: The dispatch from troupe and website only starts the workflow`
- TO: `### Requirement: The dispatch from a repository that receives the guard only starts the workflow`

## MODIFIED Requirements

### Requirement: Every Dependabot pull request has its issue
Every open pull request by `dependabot[bot]` in troupe, website, infrastructure or claude-plugins SHALL have an issue,
opened in the same repository by the Dependabot issues App. The issue SHALL be of type Task, carry the `dependencies`
label, and be on the troupe roadmap board. It SHALL have the release in progress as its milestone when its pull
request is a security update, and no milestone otherwise. One issue SHALL serve one pull request at a time.

#### Scenario: A new Dependabot pull request
- **WHEN** Dependabot opens a version update in website and the next run of `dependabot-issues` ends
- **THEN** website has an open issue for it, of type Task, labelled `dependencies`, with no milestone, and on the
  troupe roadmap board

#### Scenario: A new security update
- **WHEN** Dependabot opens a security update in website and the next run of `dependabot-issues` ends
- **THEN** website has an open issue for it, of type Task, labelled `dependencies`, in the release in progress, and on
  the troupe roadmap board

#### Scenario: A run finds nothing new
- **WHEN** every open Dependabot pull request already has its issue and its closing line
- **THEN** the run opens, edits and comments on nothing

#### Scenario: Pull requests open before the workflow
- **WHEN** the first run happens while website #44, #45 and #46 are open
- **THEN** each of the three gets its own issue in website

#### Scenario: An Actions update in claude-plugins
- **WHEN** Dependabot opens a `github-actions` version update in claude-plugins and the next run of
  `dependabot-issues` ends
- **THEN** claude-plugins has an open issue for it, of type Task, labelled `dependencies`, and on the troupe roadmap
  board

### Requirement: The workflow never runs the pull requests' code
`dependabot-issues` SHALL run from infrastructure's `main` only: when a "Dependabot Updates" run completes, when a
repository that receives the guard dispatches it, once a day, and by hand. It SHALL check out only infrastructure's
`main`, and read the pull requests through the API: their author, number, branch, title, state and description. It
SHALL NOT check out, fetch or run any file of a pull request, or read anything from its triggering event.

#### Scenario: What the workflow checks out
- **WHEN** the workflow file is read
- **THEN** its only checkout is of the repository it runs in, at the default ref, and no step fetches a pull
  request's head

#### Scenario: Started by hand from a branch
- **WHEN** someone starts `dependabot-issues` by hand on a branch other than `main`
- **THEN** GitHub refuses its environment, and the run writes nothing

#### Scenario: Pull request text is data
- **WHEN** a Dependabot pull request's title or description contains shell or workflow-expression syntax
- **THEN** the run treats it as text, and no step evaluates it

#### Scenario: The triggering event is not read
- **WHEN** the workflow file is read
- **THEN** no workflow expression in it reads `github.event`, apart from the event's name

#### Scenario: No 10-minute schedule
- **WHEN** the workflow file is read
- **THEN** its only schedule is daily

### Requirement: Only Dependabot creates or updates its branches
Each repository that gets a `.github/dependabot.yml` SHALL have a ruleset that refuses creating and updating any
branch whose name starts with `dependabot/` to everyone but Dependabot, with no bypass for org owners. It SHALL NOT
refuse Dependabot's force-push, since Dependabot rewrites its branch when it rebases, and SHALL NOT refuse deletion,
so delete-on-merge removes the branch. A change to the ruleset on GitHub SHALL show in the next plan.

#### Scenario: Every repository with a configuration has the ruleset
- **WHEN** the declared rulesets are read
- **THEN** troupe, website, infrastructure and claude-plugins each have one covering `refs/heads/dependabot/**/*`,
  refusing creation and update, whose only bypass actor is Dependabot, and `.github` has none

#### Scenario: An owner creates a Dependabot branch
- **WHEN** an org owner pushes a new branch named `dependabot/npm_and_yarn/anything` to website
- **THEN** GitHub refuses the push

#### Scenario: An owner writes to a Dependabot branch
- **WHEN** an org owner pushes a commit to an existing Dependabot branch, or uses "Update branch" on its pull
  request
- **THEN** GitHub refuses it, and the branch is unchanged

#### Scenario: Dependabot opens and rebases its pull requests
- **WHEN** Dependabot opens a pull request for an update, and later rebases it when asked with `@dependabot rebase`
- **THEN** GitHub allows both the new branch and the force-push

#### Scenario: A merged Dependabot pull request
- **WHEN** a Dependabot pull request is merged, with delete-on-merge on
- **THEN** GitHub deletes its branch

#### Scenario: The ruleset is changed on GitHub
- **WHEN** someone adds a bypass actor to a repository's Dependabot ruleset on GitHub
- **THEN** the next plan shows the ruleset returning to its declared bypass actors

### Requirement: Dependabot's runs start the workflow
Each completed "Dependabot Updates" run in troupe, website, infrastructure or claude-plugins SHALL start
`dependabot-issues` on infrastructure's `main`, whatever the run's conclusion or what asked for it. A run SHALL be
recognised by its workflow, not its title. A Dependabot pull request that run opened or rewrote SHALL have its issue
and closing line within an hour of the run completing, with nobody starting the workflow by hand.

#### Scenario: Dependabot opens a pull request in website
- **WHEN** a "Dependabot Updates" run in website opens a pull request and completes
- **THEN** a `dependabot-issues` run starts on infrastructure's `main`, and within the hour the pull request has its
  issue and its closing line

#### Scenario: Dependabot rebases a pull request in troupe
- **WHEN** a "Dependabot Updates" run in troupe rebases a pull request and drops its closing line
- **THEN** a `dependabot-issues` run starts, and within the hour the line is back and `guard` passes
  `pr-closes-issue` again

#### Scenario: A rebase asked for in a comment
- **WHEN** someone comments `@dependabot rebase` or `@dependabot recreate` on a troupe pull request, and the
  "Dependabot Updates" run it starts, titled for that one update, rewrites the description without its closing line
- **THEN** a `dependabot-issues` run starts when that run completes, and the line is back within minutes, not at
  the daily backstop

#### Scenario: Dependabot acts in infrastructure
- **WHEN** a "Dependabot Updates" run in infrastructure completes
- **THEN** a `dependabot-issues` run starts in infrastructure, with no dispatch from another repository

#### Scenario: A burst of Dependabot runs
- **WHEN** several "Dependabot Updates" runs complete within a few minutes, as on Dependabot's weekly run
- **THEN** no two `dependabot-issues` runs are in progress at once, and a run starts after the last of them
  completes

### Requirement: The dispatch from a repository that receives the guard only starts the workflow
In each repository that receives the guard, the workflow that starts `dependabot-issues` SHALL run from that
repository's `main` only. It SHALL check out nothing, SHALL NOT pass anything from its triggering event to the run it
starts, and SHALL do nothing but start `dependabot-issues` or `auto-merge` on infrastructure's `main`. It SHALL be one
of the guard's delivered files.

#### Scenario: What the dispatcher does
- **WHEN** the dispatcher's workflow file is read
- **THEN** it has no checkout step, no workflow expression that reads the event beyond choosing which workflow to
  start, and its steps only start `dependabot-issues.yml` or `auto-merge.yml` in troupe-run/infrastructure on `main`

#### Scenario: The dispatcher in infrastructure
- **WHEN** a "Dependabot Updates" run completes in infrastructure, which holds the dispatcher as its source
- **THEN** the dispatcher's job is skipped there, and it uses no environment

#### Scenario: The dispatch credential is missing
- **WHEN** troupe's dispatcher runs before `DISPATCH_APP_PRIVATE_KEY` is set
- **THEN** its run fails, and a later run, the daily backstop at the latest, reports any pull request this left
  without its issue or closing line

### Requirement: The dispatcher starts auto-merge when a pull request changes state
In each repository that receives the guard, the dispatcher SHALL start infrastructure's `auto-merge.yml` on `main`,
with no inputs, when a run of CI, `guard` or the review completes for a pull request, and when a pull request's labels
change. In infrastructure it SHALL do nothing for these events, since `auto-merge.yml` runs on them directly.

#### Scenario: CI completes in website
- **WHEN** website's CI completes on a pull request
- **THEN** the dispatcher starts `auto-merge.yml` on infrastructure's `main`, with no inputs

#### Scenario: A hold label is added in troupe
- **WHEN** the owner adds `hold` to a troupe pull request
- **THEN** the dispatcher starts `auto-merge.yml`, which takes the pull request out of the queue if the App queued it

#### Scenario: Dependabot's run
- **WHEN** a "Dependabot Updates" run completes in troupe
- **THEN** the dispatcher starts `dependabot-issues.yml` as before, and not `auto-merge.yml`

#### Scenario: CI completes in claude-plugins
- **WHEN** claude-plugins's CI, the workflow named `CI` whose job is `check`, completes on a pull request
- **THEN** the dispatcher starts `auto-merge.yml` on infrastructure's `main`, with no inputs
