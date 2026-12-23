# dependency-updates Specification

## Purpose
How Dependabot keeps each managed repository's dependencies up to date. One policy is declared in this repository,
and each repository's `.github/dependabot.yml` is generated from it and delivered by the App.

## Requirements

### Requirement: Each repository's Dependabot configuration is generated from one policy
Each managed repository with at least one declared Dependabot ecosystem SHALL get a `.github/dependabot.yml`. It SHALL
be generated from the shared policy and that repository's declared ecosystems, with one update entry per ecosystem.
A repository with no declared ecosystem SHALL get no file. The policy, the ecosystems and their labels SHALL each be
declared in one place.

#### Scenario: Each repository gets its ecosystems
- **WHEN** the generated configurations are read
- **THEN** troupe's has entries for `uv` and `github-actions`, website's for `npm` and `github-actions`, and
  infrastructure's for `uv` and `github-actions`, and each entry's directory is the policy's directory for that
  ecosystem

#### Scenario: A repository with no dependencies
- **WHEN** the generated configurations are read
- **THEN** there is none for `.github`

#### Scenario: An ecosystem with no declared directory
- **WHEN** a repository's declared ecosystems name one that the policy gives no directory
- **THEN** `scripts/check.py` fails, naming the repository and the ecosystem

### Requirement: Version updates run weekly, after a cooldown
Every update entry SHALL run version updates weekly, on the policy's day and time. Each SHALL wait the policy's
cooldown before proposing a release: the policy's patch, minor and major days where the ecosystem supports them, and
its default days otherwise. Each update SHALL be its own pull request, with no grouping, and the open pull request
limit SHALL be Dependabot's default. Security updates SHALL keep running, unaffected by the cooldown.

#### Scenario: The schedule is the same everywhere
- **WHEN** every generated configuration's entries are read
- **THEN** each has a weekly interval with the policy's day, time and timezone, and none has `groups` or
  `open-pull-requests-limit`

#### Scenario: Cooldown by kind of release
- **WHEN** the `npm` and `uv` entries are read
- **THEN** each has the policy's patch, minor and major cooldown days, the major one the longest

#### Scenario: Cooldown where an ecosystem has no release kinds
- **WHEN** a `github-actions` entry is read
- **THEN** it has the policy's default cooldown days and no patch, minor or major days

#### Scenario: A scheduled run opens version updates
- **WHEN** Dependabot's scheduled run finds a newer release of a dependency, older than the cooldown
- **THEN** it opens one pull request for that dependency's update

### Requirement: Dependabot's pull requests are Conventional and carry only declared labels
Each update entry SHALL set the commit prefix `chore` with the dependency scope, so a pull request's title and commit
read `chore(deps): …` or `chore(deps-dev): …`. Each entry SHALL set its labels to `dependencies` and its ecosystem's
declared label, both taken from the declared Dependabot labels. Dependabot's own default labels SHALL NOT be used.

#### Scenario: A version update's title
- **WHEN** Dependabot opens a version update pull request in a managed repository
- **THEN** its title starts with `chore(deps):` or `chore(deps-dev):`

#### Scenario: A version update's labels
- **WHEN** Dependabot opens a pull request from the `github-actions` entry in troupe
- **THEN** its labels are exactly `dependencies` and `github_actions`, both declared in this repository

#### Scenario: Labels follow the declaration
- **WHEN** the generated configurations are read
- **THEN** every label in every entry is the name of a label declared for that repository's Dependabot ecosystems

### Requirement: The App delivers each repository's configuration
The infrastructure App SHALL commit each generated `.github/dependabot.yml` to its repository's `main`, this
repository included, without a pull request, in a Conventional Commit naming the file and its content. A difference
from the generated content SHALL appear in the plan, and an apply SHALL restore it. A plan where nothing changed
SHALL deliver nothing.

#### Scenario: Every repository with ecosystems holds its file
- **WHEN** the managed state is read after an apply
- **THEN** troupe, website, claude-plugins and infrastructure each hold `.github/dependabot.yml` with its generated
  content, and `.github` holds none

#### Scenario: A hand edit shows as drift
- **WHEN** someone changes `.github/dependabot.yml` on `main` in any of the four repositories
- **THEN** the next plan shows the file returning to its generated content, and applying it restores that content

#### Scenario: Nothing changed
- **WHEN** a plan runs and neither the policy, the ecosystems nor the labels have changed since the last delivery
- **THEN** the plan shows no change to any `.github/dependabot.yml`

#### Scenario: The file says where it comes from
- **WHEN** someone opens `.github/dependabot.yml` in any of the four repositories
- **THEN** its opening lines say it is generated in `troupe-run/infrastructure` and is changed there

### Requirement: The file is changed only at its source in a repository that receives the guard
In each repository that receives the guard, `.github/dependabot.yml` SHALL be named in the delivered list, so the
delivered-file rule applies to it as to the guard's files.

#### Scenario: Committing a change to it in troupe
- **WHEN** a contributor in troupe commits a change to `.github/dependabot.yml`
- **THEN** the commit is refused, naming the rule and saying to change it in `troupe-run/infrastructure`

#### Scenario: The delivered list names it
- **WHEN** troupe's or website's `.github/guard-delivery.json` is read
- **THEN** it lists `.github/dependabot.yml`

### Requirement: Delivered workflows are updated only at their source
In each repository that receives the guard, the `github-actions` entry SHALL leave out every workflow the guard
delivers there, so Dependabot proposes no change to a delivered file. In this repository, which is their source, the
entry SHALL cover them. The list left out SHALL be taken from the guard's delivered files.

#### Scenario: troupe leaves out the delivered workflows
- **WHEN** troupe's `github-actions` entry is read
- **THEN** it leaves out `.github/workflows/guard.yml`, `.github/workflows/claude-review.yml` and
  `.github/workflows/dependabot-dispatch.yml`

#### Scenario: infrastructure covers them
- **WHEN** infrastructure's `github-actions` entry is read
- **THEN** it leaves out nothing

#### Scenario: A newly delivered workflow is left out too
- **WHEN** a workflow is added to the guard's delivered files
- **THEN** troupe's, website's and claude-plugins's generated `github-actions` entries leave it out, with no other
  edit

#### Scenario: Dependabot proposes no change to a delivered workflow
- **WHEN** an action pinned in a delivered workflow has a newer release, older than the cooldown
- **THEN** no Dependabot pull request in troupe, website or claude-plugins changes that delivered workflow

### Requirement: OpenTofu provider updates are covered or recorded as manual
infrastructure SHALL have an `opentofu` entry for its provider lockfile when Dependabot is shown to update a lockfile
whose providers come from `registry.opentofu.org`. Its label SHALL be declared like the other ecosystems' labels.
If Dependabot isn't shown to, there SHALL be no such entry, and the docs SHALL say provider updates are manual.

#### Scenario: Provider updates, when Dependabot supports them
- **WHEN** a throwaway repository shows that Dependabot's `opentofu` updates open a pull request that changes
  `.terraform.lock.hcl` for a `registry.opentofu.org` provider
- **THEN** infrastructure's generated configuration has an `opentofu` entry for `/tofu`, with a declared label

#### Scenario: Provider updates, when it doesn't
- **WHEN** the throwaway repository shows no such pull request
- **THEN** infrastructure's generated configuration has no `opentofu` entry, and `docs/development-workflow.md` says
  provider updates are made by hand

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

### Requirement: A Dependabot pull request closes its issue
Each open Dependabot pull request's description SHALL contain the line `Closes #<n>`, where `#<n>` is its issue. A run
that finds the line missing, whether never added or removed when Dependabot rewrote the description, SHALL add it
and leave the rest of the description as it was.

#### Scenario: The line is added
- **WHEN** a run opens an issue for a Dependabot pull request
- **THEN** the pull request's description ends with `Closes #<n>` for that issue, and the `guard` check runs again on
  the edit

#### Scenario: Dependabot rewrites the description
- **WHEN** Dependabot rebases or updates its pull request and its new description has no closing line
- **THEN** the next run puts `Closes #<n>` back, naming the same issue

#### Scenario: Merging closes the issue
- **WHEN** a Dependabot pull request with its closing line is merged into `main`
- **THEN** GitHub closes its issue as completed

### Requirement: The issue says what the update is
The issue's title SHALL name the dependency and the versions it moves between. Its body SHALL link the pull request,
whose description carries Dependabot's release notes, and give the update type: patch, minor, major, or unknown when
the versions can't be read. A requirement update's ranges SHALL be counted as the `guard` check counts them. For a
major or unknown update, the body SHALL say the update needs an OpenSpec change.

#### Scenario: A patch update
- **WHEN** a run opens the issue for website's `chore(deps): Bump zod from 4.6.5 to 4.6.7`
- **THEN** its title names zod, 4.6.5 and 4.6.7, and its body links the pull request and says the update is a patch

#### Scenario: A major update
- **WHEN** a run opens the issue for `chore(deps-dev): Bump typescript from 6.0.3 to 7.0.2`
- **THEN** its body says the update is major and needs an OpenSpec change before it can merge

#### Scenario: A requirement range within a minor series
- **WHEN** a run opens the issue for troupe's `chore(deps-dev): Update uv-build requirement from <0.14,>=0.13.0 to
  >=0.13.5,<0.14`
- **THEN** its body says the update is a patch, and doesn't say it needs an OpenSpec change

#### Scenario: A requirement range that admits a new major
- **WHEN** a run opens the issue for `Update jsonschema requirement from <5,>=4.26 to >=4.26,<6`
- **THEN** its body says the update is major and needs an OpenSpec change

#### Scenario: Versions that can't be read
- **WHEN** a Dependabot pull request's title doesn't give a version it moves from and one it moves to, or gives
  ranges whose bounds don't match one for one
- **THEN** its issue is still opened, titled from the pull request's title, and its body says the update type is
  unknown and needs an OpenSpec change

### Requirement: The release in progress is the lowest open milestone
The release in progress SHALL be the open milestone in `tofu/milestones.json` on infrastructure's `main` whose title
is the lowest version. It SHALL be found in each repository by that title. Where it isn't found, the run SHALL open
no issue in that repository, and SHALL fail, naming the repository and the title.

#### Scenario: Today's milestones
- **WHEN** a run opens the issue for a security update while `0.1.0` is the lowest open milestone declared
- **THEN** the issue's milestone is `0.1.0`

#### Scenario: The milestone is missing in a repository
- **WHEN** the declared title isn't a milestone in troupe
- **THEN** the run opens no issue in troupe, still handles website and infrastructure, and fails naming troupe and
  the title

### Requirement: A superseded update reuses its issue
When Dependabot opens a pull request for a dependency, in the same repository, ecosystem and directory, whose issue is
still open, the run SHALL relink that issue instead of opening another. It SHALL point the issue at the new pull
request, retitle it with the new versions, and comment naming both pull requests.

#### Scenario: Dependabot supersedes an update
- **WHEN** Dependabot closes website #44 (zod 4.6.5 → 4.6.7) and opens a pull request for zod 4.6.5 → 4.6.8
- **THEN** the issue opened for #44 is retitled for 4.6.8, links the new pull request, has a comment naming both, and
  the new pull request's description closes it; no second zod issue is opened

#### Scenario: The same name in another ecosystem
- **WHEN** an open issue is for an `npm` dependency and Dependabot opens a `github-actions` pull request with the same
  name
- **THEN** the run opens a new issue for it

### Requirement: An update closed without merging closes its issue as not planned
When a Dependabot pull request linked to an open issue is closed without merging, and an hour later no open
Dependabot pull request for the same dependency exists, the run SHALL close the issue as not planned with a comment
naming the pull request. A reopened pull request SHALL reopen an issue closed as not planned; an issue closed as
completed SHALL stay closed while its pull request proposes the same update.

#### Scenario: Dependabot gives up on an update
- **WHEN** a Dependabot pull request is closed without merging, and no successor opens within the hour
- **THEN** the next run after the hour closes its issue as not planned, with a comment naming the pull request

#### Scenario: Waiting for a successor
- **WHEN** a run happens less than an hour after a Dependabot pull request closed without merging
- **THEN** its issue stays open

#### Scenario: A pull request is reopened
- **WHEN** a Dependabot pull request whose issue was closed as not planned is reopened
- **THEN** the next run reopens the issue, and the pull request's description closes it

#### Scenario: A change took the update over
- **WHEN** a change's pull request that closes the issue merges, while Dependabot's pull request is still open for
  the same update
- **THEN** the issue stays closed as completed, and no new issue is opened for Dependabot's pull request

#### Scenario: Merged while the issue stays open
- **WHEN** a Dependabot pull request is merged and its issue is still open
- **THEN** the next run closes the issue as completed, with a comment naming the pull request

### Requirement: Only Dependabot's pull requests and the App's own issues are trusted
A run SHALL act only on pull requests whose author is `dependabot[bot]`, whatever their branch is named. It SHALL
treat as a pull request's issue only an issue the Dependabot issues App opened. An issue or line written by anyone else
SHALL neither be reused nor closed.

#### Scenario: A person's branch named like Dependabot's
- **WHEN** a person opens a pull request from a branch named `dependabot/npm_and_yarn/zod-4.6.8`
- **THEN** the run opens no issue for it and doesn't edit it

#### Scenario: An issue someone else wrote
- **WHEN** a person opens an issue labelled `dependencies` titled for the same dependency as a Dependabot pull request
  without one
- **THEN** the run opens the App's own issue for the pull request and leaves the person's issue as it is

#### Scenario: A closing line to someone else's issue
- **WHEN** a Dependabot pull request's description closes an issue the App didn't open
- **THEN** the run still opens the App's issue for it and adds its own closing line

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

### Requirement: A run that can't read what it needs fails without guessing
A run SHALL fail, naming what it couldn't read, when a pull request list, an issue, the milestone declaration or a
response is missing or malformed. It SHALL act on nothing that depended on what it couldn't read.

#### Scenario: A repository's pull requests can't be listed
- **WHEN** listing website's pull requests fails
- **THEN** the run changes nothing in website, still handles troupe and infrastructure, and fails naming website

#### Scenario: An issue whose marker was edited away
- **WHEN** someone edits one of the App's issues in website and removes the line that says which pull request it
  tracks
- **THEN** the run leaves that issue alone, and any Dependabot pull request whose description closes it, still
  handles every other pull request and issue in website, and fails naming the issue and how to restore the line

#### Scenario: A malformed milestone declaration
- **WHEN** `tofu/milestones.json` has no open milestone
- **THEN** the run opens no issue anywhere and fails, saying there is no release in progress

### Requirement: Outside GitHub Actions the run only reads
Run anywhere but GitHub Actions, the script SHALL read the same pull requests and issues and print what it would do,
and SHALL open, edit, comment on and close nothing.

#### Scenario: Run on a laptop
- **WHEN** the owner runs the script locally while a Dependabot pull request has no issue
- **THEN** it prints that it would open an issue for that pull request, and nothing changes on GitHub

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

### Requirement: A daily backstop does the work any run would do
`dependabot-issues` SHALL also run once a day on a schedule, and SHALL do in that run all that any other run does. That
includes what only a run more than an hour after a pull request closes can do, such as closing an issue as not planned.

#### Scenario: Dependabot gives up on an update between its runs
- **WHEN** Dependabot closes a pull request without merging, no successor opens, and no other Dependabot run follows
- **THEN** the next backstop run after the hour closes its issue as not planned

#### Scenario: A person closes a Dependabot pull request
- **WHEN** a person closes a Dependabot pull request without merging, which starts no Dependabot run
- **THEN** the next backstop run after the hour closes its issue as not planned

### Requirement: A missed event is reported
Every run, whatever started it, SHALL count as missed each open Dependabot pull request that, when the run starts,
lacks its issue, closing line or due override and was last updated over an hour ago. It SHALL fix each one, then
report the misses in one tracking issue in infrastructure, and fail. No other work it does SHALL count as a miss.

#### Scenario: A dispatch didn't happen
- **WHEN** a run finds a website pull request rebased three hours ago with no closing line
- **THEN** it puts the line back, opens or comments on the tracking issue naming the pull request, and the run fails

#### Scenario: An override missing for hours
- **WHEN** a run finds a troupe security update rebased three hours ago with its closing line but no override
- **THEN** it puts the override back, reports the pull request in the tracking issue, and the run fails

#### Scenario: Work only time or a person makes due
- **WHEN** a run's only work is closing issues whose pull requests closed over an hour ago, or merged
- **THEN** it does that work, reports no miss, and the run succeeds

#### Scenario: A pull request updated within the hour
- **WHEN** a run finds a pull request without its closing line that Dependabot rewrote 10 minutes ago
- **THEN** it puts the line back and doesn't count it as a miss

#### Scenario: The run Dependabot's change started
- **WHEN** a run started by a "Dependabot Updates" run, or by its dispatch, finds the pull request Dependabot just
  opened or rewrote without its issue or line
- **THEN** it fixes it and doesn't count it as a miss, since the pull request changed within the hour

#### Scenario: The schedule's run is replaced in the queue
- **WHEN** the daily run is waiting behind a run in progress, and a newer run replaces it in the queue
- **THEN** the newer run counts and reports misses as the daily run would have

### Requirement: The missed-event tracking issue follows the misses
The tracking issue SHALL be opened by the Dependabot issues App in infrastructure, titled "Dependabot events missed",
and put on the troupe roadmap board. A run SHALL open it when it finds misses and none is open, and comment only when
the misses differ from those last reported. Only the daily scheduled run SHALL close it, with a comment, when it read
every repository and found no miss.

#### Scenario: First misses
- **WHEN** a run finds misses and no tracking issue is open
- **THEN** it opens the tracking issue, naming each pull request and linking the run, and the board job adds it to
  the board

#### Scenario: The same misses again
- **WHEN** a later run finds the same misses the open issue last reported
- **THEN** it adds no comment

#### Scenario: Back to normal
- **WHEN** the daily scheduled run reads every repository, finds no miss, and the tracking issue is open
- **THEN** it closes the issue with a comment linking the run

#### Scenario: A clean run soon after a miss
- **WHEN** a run started by Dependabot's activity finds no miss minutes after another run reported one
- **THEN** the tracking issue stays open, since the miss's cause, such as a missing key, may still be there

#### Scenario: An issue someone else opened with the same title
- **WHEN** an open issue has the tracking title but wasn't opened by the App
- **THEN** no run comments on it or closes it

### Requirement: A security update is told by the repository's open alerts
A Dependabot pull request SHALL count as a security update when its repository has an open Dependabot alert for the
same ecosystem and package whose first patched version is at or below the version the pull request moves to, or when
that alert has a patched version and the pull request's version can't be read. Any other pull request SHALL count as a
version update, whatever its branch, labels or title say.

#### Scenario: A pull request that fixes an open alert
- **WHEN** website has an open alert for npm's `zod` first patched in `4.6.6`, and Dependabot opens `Bump zod from
  4.6.5 to 4.6.7`
- **THEN** the run counts the pull request as a security update

#### Scenario: A version update for a package with no alert
- **WHEN** Dependabot opens `Bump typescript from 6.0.3 to 7.0.2` in website, and website has no open alert for
  `typescript`
- **THEN** the run counts the pull request as a version update

#### Scenario: An alert that's already fixed
- **WHEN** website's only alerts for npm's `undici` are fixed or dismissed, and Dependabot opens a pull request for
  `undici`
- **THEN** the run counts the pull request as a version update

#### Scenario: A pull request that stops short of the fix
- **WHEN** website has an open alert for `fast-uri` first patched in `3.1.9`, and Dependabot opens `Bump fast-uri from
  3.1.7 to 3.1.8`
- **THEN** the run counts the pull request as a version update

#### Scenario: The same name in another ecosystem
- **WHEN** a repository has an open npm alert for a package, and Dependabot opens a `github-actions` pull request with
  the same name
- **THEN** the run counts the pull request as a version update

#### Scenario: A version that can't be read
- **WHEN** a repository has an open alert with a patched version for a package, and Dependabot's pull request for it
  gives no version the run can read
- **THEN** the run counts the pull request as a security update

#### Scenario: A title that names no package
- **WHEN** Dependabot's pull request title can't be read for a package, such as `Bump the npm group with 3 updates`
- **THEN** the run counts it as a security update while the repository has any open alert with a patched version, and
  as a version update otherwise

### Requirement: A run that can't read a repository's alerts opens no issue there
A run SHALL read each repository's open Dependabot alerts before opening or relinking any issue in it. When the alerts
can't be read, or a pull request's ecosystem has no known alert ecosystem, the run SHALL open and relink no issue that
depended on it, still handle the other repositories, and fail, naming the repository and what it couldn't read.

#### Scenario: The alerts can't be read
- **WHEN** reading website's Dependabot alerts fails, as it would if the App lost its alerts permission
- **THEN** the run opens and relinks no issue in website, still handles troupe and infrastructure, and fails naming
  website and its alerts

#### Scenario: An ecosystem with no known alert ecosystem
- **WHEN** a Dependabot pull request's branch names an ecosystem the run can't map to an alert ecosystem
- **THEN** the run opens no issue for that pull request and fails, naming the ecosystem and where to add it

### Requirement: A run never takes a milestone off an issue
A run SHALL set a milestone only when it opens an issue, or when it relinks an issue that has no milestone to a
security update. It SHALL NOT remove or change a milestone an issue already has, whoever set it.

#### Scenario: A security update supersedes a version update
- **WHEN** an open issue with no milestone is relinked to a new pull request that is a security update
- **THEN** the issue's milestone becomes the release in progress

#### Scenario: A version update supersedes a security update
- **WHEN** an open issue in `0.1.0` is relinked to a new pull request that is a version update
- **THEN** the issue stays in `0.1.0`

#### Scenario: A milestone set by hand
- **WHEN** someone puts a version update's issue in `0.2.0`, and a later run handles its pull request
- **THEN** the issue stays in `0.2.0`

### Requirement: A shipped runtime dependency's security update releases a fix
A Dependabot pull request SHALL get release-please's commit override in its description when it counts as a security
update, its title starts `chore(deps):`, and its ecosystem is declared as shipping in its repository. The override
SHALL read the pull request's title with `chore(deps):` replaced by `fix(deps):`. Every other pull request SHALL get
none, so it releases nothing on its own.

#### Scenario: A security update to a runtime dependency in troupe
- **WHEN** troupe has an open alert for uv's `eventsourcing` first patched in `9.5.6`, and Dependabot opens
  `chore(deps): Bump eventsourcing from 9.5.5 to 9.5.6`
- **THEN** after the next run its description holds an override block reading
  `fix(deps): Bump eventsourcing from 9.5.5 to 9.5.6`, as well as its closing line

#### Scenario: A version update in troupe
- **WHEN** Dependabot opens `chore(deps): Bump eventsourcing from 9.5.5 to 9.5.6` in troupe, and troupe has no open
  alert for it
- **THEN** its description gets its closing line and no override

#### Scenario: A security update to a development dependency
- **WHEN** troupe has an open alert for uv's `pytest`, and Dependabot opens `chore(deps-dev): Bump pytest from 9.1.0 to
  9.1.1`
- **THEN** its description gets no override, and its issue is still in the release in progress

#### Scenario: A security update in an ecosystem that doesn't ship
- **WHEN** a security update opens from troupe's `github-actions` entry, or from website or infrastructure
- **THEN** its description gets no override

#### Scenario: Dependabot rewrites the description
- **WHEN** Dependabot rebases a security update that had its override, and rewrites its description without it
- **THEN** the next run puts the override back

#### Scenario: The release pull request
- **WHEN** a security update with its override and a version update both merge by rebase into troupe's `main` through
  the merge queue, while troupe is at `0.1.0`
- **THEN** troupe's release pull request lists the security update under bug fixes and releases `0.1.1`, and doesn't
  list the version update

#### Scenario: A change outside every shipped package
- **WHEN** a pull request with an override changes only files outside troupe's release-please package paths, such as
  the root `uv.lock`
- **THEN** it releases nothing

### Requirement: The ecosystems whose runtime dependencies ship are declared once
Which repositories' Dependabot ecosystems ship in a release SHALL be declared in one place in this repository.
`scripts/check.py` SHALL fail when the declaration names a repository or ecosystem that isn't declared for Dependabot,
naming it. The declaration SHALL NOT change any generated Dependabot configuration.

#### Scenario: troupe's Python packages ship
- **WHEN** the declaration is read
- **THEN** it names troupe's `uv` ecosystem, and nothing else

#### Scenario: An undeclared ecosystem
- **WHEN** the declaration names `npm` for troupe, which troupe's Dependabot ecosystems don't include
- **THEN** `scripts/check.py` fails, naming troupe and `npm`

#### Scenario: The generated files don't change
- **WHEN** the generated configurations are read after the declaration is added
- **THEN** each is the same as before

### Requirement: A run never takes an override away
A run SHALL add an override only to an open pull request that's due one, and SHALL NOT remove or change an override
already in a description, whoever wrote it. A pull request that stops counting as a security update keeps its override
until someone removes it by hand.

#### Scenario: The alert is dismissed before the merge
- **WHEN** a security update has its override, and the owner dismisses its alert before merging it
- **THEN** the next run leaves the override in the description

#### Scenario: An override removed by hand from a version update
- **WHEN** someone removes the override from a pull request that no longer counts as a security update
- **THEN** the next run doesn't put it back

### Requirement: An entry ignores only the dependencies declared for it
The dependencies each repository's Dependabot entry ignores SHALL be declared in one place in this repository, per
repository and ecosystem, as a list of names in which `*` matches any characters. Each name SHALL be rendered as an
`ignore` condition naming only that dependency, in that repository's entry for that ecosystem. An entry with no
declared names SHALL have no `ignore`.

#### Scenario: troupe's uv entry ignores its workspace members
- **WHEN** troupe's generated configuration is read
- **THEN** its `uv` entry ignores `troupe` and `troupe-*`, with no versions or update types, and its `github-actions`
  entry ignores nothing

#### Scenario: No other entry ignores anything
- **WHEN** infrastructure's and website's generated configurations are read
- **THEN** none of their entries has an `ignore`

### Requirement: A malformed ignore declaration fails the check
`scripts/check.py` SHALL fail, naming the repository and ecosystem, when the ignore declaration names a repository or
ecosystem that isn't declared for Dependabot, or gives one an empty list or the same name twice.

#### Scenario: An undeclared ecosystem
- **WHEN** the declaration names `npm` for troupe, which troupe's Dependabot ecosystems don't include
- **THEN** `scripts/check.py` fails, naming troupe and `npm`

#### Scenario: An undeclared repository
- **WHEN** the declaration names a repository that isn't declared for Dependabot
- **THEN** `scripts/check.py` fails, naming that repository

#### Scenario: An empty list
- **WHEN** the declaration gives troupe's `uv` an empty list
- **THEN** `scripts/check.py` fails, naming troupe and `uv`

#### Scenario: A repeated name
- **WHEN** the declaration names `troupe` twice in troupe's `uv` list
- **THEN** `scripts/check.py` fails, naming troupe, `uv` and `troupe`

### Requirement: The dispatcher starts auto-merge when a pull request changes state
In each repository that receives the guard, the dispatcher SHALL start infrastructure's `auto-merge.yml` on `main`,
with no inputs, for the CI, `guard` and review runs and the label changes that start the evaluator (spec:
auto-merge). In infrastructure it SHALL do nothing for these events, since `auto-merge.yml` runs on them directly.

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

### Requirement: The dispatcher starts no job for an event auto-merge ignores
The dispatcher's auto-merge job SHALL be skipped, before it starts, for a run or label change that doesn't start the
evaluator: a cancelled or skipped run on a pull request or push, a merge-queue run that passed or skipped, and a
label other than `hold`.

#### Scenario: A cancelled guard run in troupe
- **WHEN** troupe's `guard` run on a pull request concludes `cancelled`
- **THEN** the dispatcher's auto-merge job is skipped, and `auto-merge.yml` isn't started

#### Scenario: Dependabot labels its pull request in website
- **WHEN** Dependabot adds `dependencies` to a website pull request
- **THEN** both of the dispatcher's jobs are skipped

### Requirement: A Dependabot pull request reused for a newer update gets a new issue
When an open Dependabot pull request's issue was closed as completed and the pull request now proposes a different
update than that issue was for, the run SHALL open a new issue for it, as for a new pull request, and add its closing
line. It SHALL comment on each issue naming the other, and SHALL NOT reopen the completed issue. The newest of the
App's issues that name a pull request is its issue.

#### Scenario: Dependabot reuses a pull request after a change took its update over
- **WHEN** a change closes website #172 (Starlight 0.42.11 → 0.43.1) as completed, and Dependabot then rewrites its
  still-open #168 as Starlight 0.43.1 → 0.43.2 with no closing line
- **THEN** the next run opens a new issue in website for #168, of type Task, labelled `dependencies`, and on the
  troupe roadmap board. #168's description ends with `Closes #<new>`, #172 stays closed as completed, and each of the
  two issues has a comment naming the other

#### Scenario: The next run after the new issue
- **WHEN** a run finds #168 with its closing line to the new issue, and #172 still closed
- **THEN** it opens, edits and comments on nothing

#### Scenario: An issue whose update can't be told
- **WHEN** an open Dependabot pull request's issue was closed as completed, and neither the issue's marker nor its
  title says which update it was for
- **THEN** the issue stays closed, no issue is opened, and the run reports the issue and fails

### Requirement: The OpenSpec pin is checked against npm weekly
A check in troupe-run/infrastructure SHALL compare the OpenSpec version `.github/workflows/guard.yml` pins
(`OPENSPEC_VERSION`) with the version npm's registry gives as `latest` for `@fission-ai/openspec`. It SHALL run every
week on a schedule and by hand, from `main`, and SHALL NOT run on pull requests. It SHALL NOT change the pin.

#### Scenario: A newer release is published
- **WHEN** `guard.yml` pins `2.4.1` and npm's `latest` is `2.5.0`
- **THEN** the next weekly run finds the pin behind, and `guard.yml` is unchanged

#### Scenario: The pin is current
- **WHEN** `guard.yml` pins `2.4.1` and npm's `latest` is `2.4.1`
- **THEN** the run finds the pin current

### Requirement: A pin behind npm keeps one tracking issue
The check SHALL keep one issue in troupe-run/infrastructure, titled "OpenSpec pin is behind", labelled
`dependencies` and opened by the workflow's own token. It SHALL open the issue when `latest` is newer than the pin and
none is open, replace its body when either version differs from the body's, and close it with a comment when the pin
is at or past `latest`. A pin behind SHALL NOT fail the run.

#### Scenario: The pin falls behind
- **WHEN** the pin is `2.4.1`, `latest` is `2.5.0` and no such issue is open
- **THEN** the run opens "OpenSpec pin is behind", naming both versions, and succeeds

#### Scenario: Another release while the issue is open
- **WHEN** the issue names `2.5.0` and `latest` is now `2.6.0`
- **THEN** the run replaces the body to name `2.6.0`, and opens no second issue

#### Scenario: The pin catches up
- **WHEN** the issue is open and the pin is now `latest`
- **THEN** the run closes the issue with a comment naming the version

### Requirement: The issue says how to move the pin
The tracking issue's body SHALL name the pinned version and `latest`, link the OpenSpec releases page, and point to
"Moving the OpenSpec version" in `docs/tool-versions.md`. It SHALL say to run `openspec update` at `latest` in
each governed repository and read the whole diff first, then validate each repository's `main`, before the pin moves.

#### Scenario: Reading the issue
- **WHEN** the issue is opened for pin `2.4.1` and `latest` `2.5.0`
- **THEN** its body names both, links the releases, and names the procedure to follow
- **AND** it says to work out each repository's `openspec update` diff at `2.5.0` before moving the pin

### Requirement: A newly opened issue goes on the board
When the check opens the tracking issue, a separate job SHALL add it to the troupe roadmap board (project 1) with the
board App's token from infrastructure's `board` environment, after checking that what it was handed is an issue URL
in troupe-run/infrastructure. Only that job SHALL be able to read the App's key.

#### Scenario: An issue is opened
- **WHEN** a run opens the tracking issue
- **THEN** the board job adds it to the troupe roadmap board

#### Scenario: Nothing is opened
- **WHEN** a run edits, closes or leaves the issue
- **THEN** the board job doesn't run

### Requirement: What can't be read fails the run
When `guard.yml` doesn't set `OPENSPEC_VERSION` exactly once to an exact version, or npm's answer can't be read or
isn't an exact version, the run SHALL fail, naming what it couldn't read and why, and SHALL leave the tracking issue as
it is.

#### Scenario: The registry can't be reached
- **WHEN** the request to npm's registry fails
- **THEN** the run fails naming the registry and the error, and opens, edits and closes nothing

#### Scenario: The pin is a range
- **WHEN** `guard.yml` sets `OPENSPEC_VERSION: ^2.4.1`
- **THEN** the run fails naming `guard.yml` and the value, and touches no issue

### Requirement: Run elsewhere, the check only reads
Run anywhere but GitHub Actions, the check SHALL read the pin, npm's `latest` and the open issue, print what it would
do, and SHALL NOT open, edit or close any issue.

#### Scenario: Run locally
- **WHEN** a person runs the check on their machine and the pin is behind
- **THEN** it prints that it would open the issue, and opens nothing

### Requirement: A hold label change reaches the dispatcher through an unprivileged run
Each repository that receives the guard SHALL hold the delivered "hold label" workflow. It SHALL run on a pull
request's label changes, with no permissions, secrets or environment, and its job SHALL run only when the label is
`hold`. The dispatcher SHALL learn of a `hold` change from that run's completion, not from the label event itself.

#### Scenario: The owner adds hold in website
- **WHEN** the owner adds `hold` to a website pull request
- **THEN** website's "hold label" run succeeds, and its completion starts the dispatcher, which starts
  `auto-merge.yml` on infrastructure's `main`

#### Scenario: Dependabot labels its pull request in troupe
- **WHEN** Dependabot adds `dependencies` to a troupe pull request
- **THEN** the "hold label" run's job is skipped, and so are both of the dispatcher's jobs for its completion

### Requirement: The dispatcher never triggers on pull_request_target
The dispatcher SHALL NOT trigger on `pull_request_target`, which GitHub blocks on a public repository that has no
Actions event policy allowing it. No run of the dispatcher SHALL fail at startup for that reason.

#### Scenario: A label change in claude-plugins
- **WHEN** any label is added to or removed from a claude-plugins pull request
- **THEN** no dispatcher run concludes `startup_failure`
