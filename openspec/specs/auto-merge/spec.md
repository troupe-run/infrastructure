# auto-merge Specification

## Purpose
Queues the pull requests that pass the safe-PR rule decided in #319 into the merge queue without the owner, in troupe,
infrastructure, website and claude-plugins, and records on each pull request what the rule saw, with switches the owner controls.

## Requirements

### Requirement: A pull request is queued only when every condition holds
The evaluator SHALL queue a pull request only when every condition of the safe-PR rule holds on its current head.
Any one condition failing SHALL leave it unqueued. The run's summary SHALL name, for each open pull request it
judged, the first condition that failed, or that it qualified.

#### Scenario: Everything holds
- **WHEN** a troupe pull request changes 300 code lines in 6 files, its highest function complexity is 9, and every
  other condition holds, with `AUTO_MERGE=on`
- **THEN** the evaluator queues it

#### Scenario: One condition fails
- **WHEN** the same pull request has one nit conversation unresolved
- **THEN** it isn't queued, and the run's summary names the open conversation

### Requirement: Only a ready pull request from the same repository qualifies
A pull request SHALL qualify only when it's open, isn't a draft, targets `main`, has its head branch in the same
repository, has no `hold` label, and GitHub reports no merge conflict.

#### Scenario: A draft
- **WHEN** a pull request is still a draft
- **THEN** it isn't queued

#### Scenario: A fork
- **WHEN** a pull request's head branch is in a fork
- **THEN** it isn't queued, whatever else holds

#### Scenario: A conflict
- **WHEN** GitHub reports the pull request as conflicting with `main`
- **THEN** it isn't queued

### Requirement: Every required check is green on the head
A pull request SHALL qualify only when every status check that `main`'s rules require has passed on its head commit,
as GitHub reports them now, a skipped check counting as passed.

#### Scenario: A required check failed
- **WHEN** `check` failed on the head
- **THEN** it isn't queued

#### Scenario: A required check is still running
- **WHEN** `guard (workflow rules)` hasn't finished on the head
- **THEN** it isn't queued yet, and a later run judges it again

#### Scenario: A skipped plan
- **WHEN** infrastructure's `plan (pull request)` is skipped because nothing OpenTofu reads changed
- **THEN** that check counts as passed

### Requirement: Claude's review read everything
A pull request off the Dependabot path SHALL qualify only when the review of its head completed with coverage
`complete`. When every commit after the last commit whose review completed with coverage `complete` changes only files
under `openspec/`, that review SHALL count for the head.

#### Scenario: Coverage at the floor only
- **WHEN** the head's review completed, read every source and test file, and left prose unread (`incomplete`)
- **THEN** it isn't queued

#### Scenario: An archive-only push
- **WHEN** the review of commit A was complete, and the only commit since moves `openspec/changes/auto-merge/` into
  `openspec/changes/archive/`
- **THEN** A's review counts, and the condition holds

#### Scenario: A code push after the complete review
- **WHEN** a commit after the complete review changes `scripts/auto_merge.py`
- **THEN** the earlier review doesn't count, and the head's own review decides

#### Scenario: No review result
- **WHEN** the head's review result can't be found or read
- **THEN** it isn't queued, and the run's summary says the result couldn't be read

### Requirement: No conversation is open and no change is requested
A pull request SHALL qualify only when none of its review conversations is unresolved, whatever its tier, and no
reviewer's latest review requests changes.

#### Scenario: An open decision
- **WHEN** a decision conversation is still open
- **THEN** it isn't queued

#### Scenario: A person's open conversation
- **WHEN** a conversation the owner opened is unresolved
- **THEN** it isn't queued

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

### Requirement: Every commit is a person's and the head was pushed by the author
A pull request off the Dependabot path SHALL qualify only when no commit it adds is authored or committed by a bot
account, and every workflow run GitHub started for its head from a pull request event was started by the pull
request's author. A commit or a run whose author, committer or actor can't be read, or a head with no such run, SHALL
fail the condition.

#### Scenario: A commit from the merge App
- **WHEN** a commit on the pull request's branch was committed by `troupe-run-merge[bot]`
- **THEN** it isn't queued, whatever else holds

#### Scenario: A commit authored by another bot
- **WHEN** a commit was authored by `dependabot[bot]` on a person's pull request
- **THEN** it isn't queued

#### Scenario: Someone else pushed the head
- **WHEN** the pull request's author is A, and its head's `pull_request` runs were started by B
- **THEN** it isn't queued

#### Scenario: The pusher can't be read
- **WHEN** listing the head's workflow runs fails, or finds none from a pull request event
- **THEN** it isn't queued, and the run's summary says the pusher couldn't be read

### Requirement: The issues it closes are neither decisions nor blocked
A pull request SHALL qualify only when every issue it closes, through its description's closing lines or GitHub's
closing references, in any repository, isn't of type Decision, has no `needs:owner` label, and is blocked by
no open issue. An issue or dependency that can't be read SHALL fail the condition.

#### Scenario: It closes a Decision
- **WHEN** the pull request closes an issue of type Decision
- **THEN** it isn't queued

#### Scenario: It closes an issue waiting on the owner
- **WHEN** an issue it closes has the `needs:owner` label
- **THEN** it isn't queued

#### Scenario: It closes a blocked issue
- **WHEN** it closes troupe-run/troupe#278, which is blocked by troupe-run/infrastructure#272, still open
- **THEN** it isn't queued

#### Scenario: A dependency can't be read
- **WHEN** reading a closed issue's blocked-by list fails
- **THEN** it isn't queued, and the run's summary names the issue

### Requirement: Nothing protected changes
A pull request SHALL qualify only when no changed path matches its repository's protected list and it deletes no
component. Deleting any `pyproject.toml`, any `package.json`, or any `openspec/specs/*/spec.md` SHALL count as
deleting a component. Every path in the repository's `.github/guard-delivery.json` SHALL be protected.

#### Scenario: A workflow
- **WHEN** a website pull request changes `.github/workflows/deploy.yml`
- **THEN** it isn't queued

#### Scenario: Masking code
- **WHEN** a troupe pull request changes `packages/troupe/src/troupe/core/masking.py`
- **THEN** it isn't queued

#### Scenario: A deleted plugin
- **WHEN** a troupe pull request deletes `plugins/runner-foo/pyproject.toml` with the rest of that plugin
- **THEN** it isn't queued

#### Scenario: The rule's own files
- **WHEN** an infrastructure pull request changes `auto-merge.toml`, `scripts/auto_merge.py` or `oob/`
- **THEN** it isn't queued

### Requirement: The change is within the size and complexity limits
A pull request SHALL qualify only when its changed lines, its changed files, the highest cyclomatic complexity of any
function it adds or makes more complex, and the sum of those rises (a new function's whole complexity) are each within
the limit its repository's config sets.

#### Scenario: Too many lines
- **WHEN** a pull request changes 1,200 code lines and the limit is 800
- **THEN** it isn't queued, and the summary says 1200 > 800

#### Scenario: One complex function
- **WHEN** a pull request adds one function of complexity 18, and the limit is 15
- **THEN** it isn't queued, though the blocking complexity gate at 25 passes

#### Scenario: An edit inside a complex function that adds no branching
- **WHEN** a pull request changes one line inside an existing function of complexity 25, and its complexity stays 25
- **THEN** that function counts for nothing toward the complexity limits

#### Scenario: A function made simpler
- **WHEN** a pull request lowers a function's complexity from 20 to 16
- **THEN** that function counts for nothing toward the complexity limits

#### Scenario: A similar line in many files
- **WHEN** a pull request adds one similar line to each of 40 files, with no new branching
- **THEN** it isn't queued for its 40 files (limit 30), and its complexity limits pass

### Requirement: Generated files and prose don't count toward the line limit
The line count SHALL leave out lock files, recorded fixtures, `openspec/`, `docs/` and Markdown files, as the config
lists them. The file count SHALL leave out only the generated files. Complexity SHALL be measured on non-test source
files in the config's languages.

#### Scenario: A lock file
- **WHEN** a pull request changes 3,000 lines of `uv.lock` and 100 lines of code
- **THEN** it counts 100 changed lines

#### Scenario: A long design
- **WHEN** a pull request adds a 600-line `design.md` and 200 lines of code
- **THEN** it counts 200 changed lines

### Requirement: The rule's settings live in one config file
The protected list, the line and file exclusions, the four limits and the Dependabot path's settings SHALL be read
from `auto-merge.toml` in infrastructure, per repository where they vary, and from nowhere else. An unknown key, a
wrong type, a missing repository, a negative limit or an unknown update type SHALL fail the run, naming the key.

#### Scenario: A misspelt limit
- **WHEN** the config has `max_line = 800` instead of `max_lines`
- **THEN** the run fails, naming `max_line` and the valid keys, and queues nothing

#### Scenario: Default limits
- **WHEN** the config is read as delivered by this change
- **THEN** each repository's limits are 800 lines, 30 files, complexity 15 and an increase of 40

#### Scenario: The Dependabot settings
- **WHEN** the config is read as delivered by this change
- **THEN** Dependabot's minor and patch updates qualify, majors don't, and its manifests are `pyproject.toml` and
  `package.json` with the lockfiles `uv.lock` and `package-lock.json`

#### Scenario: An unknown update type
- **WHEN** the config's Dependabot update types list `breaking`
- **THEN** the run fails, naming the key and the valid types, and queues nothing

### Requirement: A repository variable switches it per repository
In each repository, the variable `AUTO_MERGE` SHALL decide what the evaluator does there: `on` queues, `dry-run` only
comments, and `off` or unset does nothing. Any other value SHALL be an error, reported in the run, and SHALL queue and
comment nothing in that repository.

#### Scenario: Unset
- **WHEN** website has no `AUTO_MERGE` variable
- **THEN** nothing is queued or commented there

#### Scenario: A wrong value
- **WHEN** troupe's `AUTO_MERGE` is `yes`
- **THEN** the run reports the bad value, says `off`, `dry-run` and `on` are valid, and does nothing in troupe

#### Scenario: Dry-run
- **WHEN** `AUTO_MERGE=dry-run` and a pull request qualifies
- **THEN** it isn't queued, and it gets one "would have queued" comment for that head

### Requirement: A queued pull request records why
When it queues a pull request, the evaluator SHALL add the `auto-merged` label and post one comment. The comment SHALL
give the rule's version, the head SHA, and what each condition saw, with links to the check runs.

#### Scenario: The comment
- **WHEN** a pull request is queued
- **THEN** its comment lists the required checks with their runs, the review's coverage, the issues closed, the
  protected-path result, and the lines, files, highest complexity and increase against their limits

### Requirement: Dry-run comments once per head
In dry-run, the evaluator SHALL post one "would have queued" comment per head SHA that qualifies, with the same
content as a queued pull request's, and SHALL add no label.

#### Scenario: Several runs on one head
- **WHEN** the evaluator runs four times while a qualifying pull request's head stays the same
- **THEN** the pull request has one "would have queued" comment for that head

#### Scenario: A new push
- **WHEN** the pull request gets a new head that still qualifies
- **THEN** it gets a second comment, for the new head

### Requirement: The queueing names the head it judged
The evaluator SHALL queue a pull request with the head SHA it judged, so a push made after the judging makes the
queueing fail, and nothing it didn't judge is queued.

#### Scenario: A push during the run
- **WHEN** a commit is pushed between the evaluator's reading of the pull request and its queueing
- **THEN** GitHub refuses the queueing, and the next run judges the new head

### Requirement: The hold label stops it
A pull request with the `hold` label SHALL NOT be queued. When a pull request the App queued gets the label while
still in the queue, the evaluator SHALL take it out of the queue.

#### Scenario: Held before it qualifies
- **WHEN** a qualifying pull request has `hold`
- **THEN** it isn't queued

#### Scenario: Held while queued
- **WHEN** the owner adds `hold` to a pull request the App queued, which hasn't merged yet
- **THEN** the next run takes it out of the queue

### Requirement: A head is queued at most once
The evaluator SHALL queue a given head SHA of a pull request at most once. A head that left the queue without
merging SHALL stay out until a person queues it, or a new push gives a new head. A merge-queue drop that isn't the
pull request's fault is the exception, re-queued as "A merge-queue drop for runner capacity only is re-queued" and
"A merge-queue drop for a flaky leg is re-queued" say.

#### Scenario: The owner takes it out of the queue
- **WHEN** the owner removes a pull request the App queued from the queue
- **THEN** no later run queues it again on that head

#### Scenario: The queue drops it
- **WHEN** the merge queue drops the pull request because a check in its group failed its tests
- **THEN** it isn't queued again on that head, and re-queueing it is the owner's

### Requirement: The evaluator never runs a pull request's code
The evaluator SHALL run only `main`'s files in infrastructure. It SHALL read pull requests through GitHub's API and as
git data, and SHALL execute nothing from them.

#### Scenario: A pull request changes the evaluator
- **WHEN** an open pull request changes `scripts/auto_merge.py`
- **THEN** the evaluator judges it with `main`'s copy, and the pull request isn't queued because the file is protected

### Requirement: The evaluator runs on events and on a backstop
The evaluator SHALL run when a CI, `guard` or review run that can change a verdict completes, or a pull request's
`hold` label changes, in troupe, infrastructure, website or claude-plugins, and on a 15-minute schedule as a
best-effort backstop, which GitHub may start late or not at all. Each run SHALL judge every open pull request in
those four repositories.

#### Scenario: A conversation is resolved
- **WHEN** the last open conversation on a qualifying pull request is resolved, which starts no workflow
- **THEN** the next run, started by an event in any of the four repositories or by the schedule, judges it and
  queues it

#### Scenario: CI completes in troupe
- **WHEN** CI completes on a troupe pull request
- **THEN** troupe's dispatcher starts the evaluator, which judges that pull request

#### Scenario: CI completes in claude-plugins
- **WHEN** CI completes on a claude-plugins pull request
- **THEN** claude-plugins's dispatcher starts the evaluator, which judges that pull request

#### Scenario: The schedule starts late
- **WHEN** GitHub starts the 15-minute schedule hours late, or skips it
- **THEN** nothing else in the evaluator changes, and the next run judges every open pull request

### Requirement: A completed run starts the evaluator only when it can change a verdict
A CI, `guard` or review run SHALL start the evaluator when it passes or fails on a pull request or a push, and when
a merge-queue run concludes anything but passed or skipped, since that's how a drop reaches the re-queue path. A
pull request's or push's run that was cancelled or skipped, and a merge-queue run that passed or skipped, SHALL NOT
start it. The choice SHALL be made from the event, before a job starts.

#### Scenario: CI passes on a pull request
- **WHEN** CI concludes `success` on a pull request
- **THEN** the evaluator runs

#### Scenario: guard passes on a push to a pull request's branch
- **WHEN** `guard` concludes `success` on a push to a branch, which is where its required check can come from
- **THEN** the evaluator runs

#### Scenario: A run cancelled by a newer push
- **WHEN** a pull request's CI run concludes `cancelled`
- **THEN** the evaluator doesn't run for it; the newer push's run starts it when it completes

#### Scenario: The review skips a comment that isn't a reply
- **WHEN** a review run started by a comment concludes `skipped`
- **THEN** the evaluator doesn't run for it

#### Scenario: A merge-queue run fails
- **WHEN** CI concludes `failure` or `cancelled` in a merge group
- **THEN** the evaluator runs, and judges the drop on the re-queue path

#### Scenario: A merge-queue run passes
- **WHEN** `guard` concludes `success`, or the review concludes `skipped`, in a merge group
- **THEN** the evaluator doesn't run for it

### Requirement: Only a hold label change starts the evaluator
A pull request's label change SHALL start the evaluator only when the label is `hold`, the one pull-request label
it reads. The choice SHALL be made from the event, before a job starts.

#### Scenario: The owner adds hold
- **WHEN** the owner adds `hold` to a pull request the App queued
- **THEN** the evaluator runs, and takes the pull request out of the queue

#### Scenario: The App labels a pull request it queued
- **WHEN** the App adds `auto-merged`, or Dependabot adds `dependencies`
- **THEN** the evaluator doesn't run for it

### Requirement: An event that starts no evaluation never displaces one that does
Only a run whose judge job starts SHALL enter the evaluator's concurrency group. A run whose job is skipped SHALL NOT
cancel or replace a pending run that would judge.

#### Scenario: A skipped event while a run waits
- **WHEN** an evaluator run waits behind one in progress, and a cancelled CI run then completes
- **THEN** the waiting run still judges, and the run for the cancelled CI run is skipped

### Requirement: Auto-merge is on in the governed repositories
OpenTofu SHALL set `AUTO_MERGE` to `on` in troupe, infrastructure and website, as the owner decided after the dry-run
week (#320, 2026-11-28), and in claude-plugins from its governance (#494). Changing any of them SHALL be a reviewed
change to the declaration and a plan the owner approves; setting one to `off` on GitHub stays the break-glass.

#### Scenario: The declared switches
- **WHEN** the declaration in `tofu/` is read
- **THEN** `AUTO_MERGE` is `on` in troupe, infrastructure, website and claude-plugins, and declared for no other
  repository

#### Scenario: A qualifying pull request after the apply
- **WHEN** a pull request in any of the four repositories qualifies
- **THEN** it is queued and labelled `auto-merged`, and gets no "would have queued" comment

### Requirement: The evaluator's token asks for every permission the merge App is declared with
The workflow SHALL mint the evaluator's token with a permission for each one `oob/` declares for `troupe-run-merge`
(all but `metadata`, which every token has), Variables read included, so the evaluator can read each repository's
`AUTO_MERGE`. A permission the action reads but doesn't declare as an input SHALL still be asked for, as the step's
`INPUT_PERMISSION-*` environment variable.

#### Scenario: The Variables input is dropped
- **WHEN** `INPUT_PERMISSION-ACTIONS-VARIABLES: read` is removed from the token step's environment
- **THEN** the workflow test fails, naming the declared permissions the token no longer asks for

#### Scenario: A run after the switch is on
- **WHEN** the evaluator runs with `AUTO_MERGE=on` in each of the four repositories
- **THEN** it reads each switch without a 403, and reports each repository as `on`

### Requirement: A Dependabot pull request is judged on the Dependabot path
The evaluator SHALL judge a pull request on the Dependabot path when, and only when, GitHub's API reports its author as
Dependabot's account: a bot with Dependabot's account id. Its title, branch name and body SHALL NOT decide the path.
On that path, every condition of the rule SHALL apply except the ones this spec says the path replaces.

#### Scenario: A Dependabot pull request
- **WHEN** troupe-run/troupe#579, opened by `dependabot[bot]`, is judged
- **THEN** it's judged on the Dependabot path, and the run's record says so

#### Scenario: A person's pull request that looks like Dependabot's
- **WHEN** a person opens a pull request titled "chore(deps): Bump ruff from 0.17.5 to 0.17.6" on a branch named
  `dependabot/uv/ruff-0.17.6`
- **THEN** it's judged on the usual path, as a person's pull request

#### Scenario: Another bot's pull request
- **WHEN** a release pull request opened by `troupe-run-release[bot]` is judged
- **THEN** it isn't judged on the Dependabot path, and isn't queued, because its commits are a bot's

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

### Requirement: On the Dependabot path the head's runs were started by Dependabot
On the Dependabot path, a pull request SHALL qualify only when every workflow run GitHub started for its head from a
pull request event was started by an account the config lists for Dependabot's pull requests, as both its actor and
its triggering actor. This replaces "the head was pushed by the author" on that path only. A head with no such run, or
runs that can't be listed, SHALL fail the condition.

#### Scenario: Dependabot and the issue-linking App
- **WHEN** the head's runs were started by `dependabot[bot]` and `troupe-run-dependabot[bot]`
- **THEN** the condition holds

#### Scenario: Someone else started a run
- **WHEN** one of the head's runs was started by the owner
- **THEN** it isn't queued

### Requirement: On the Dependabot path only a minor or patch update qualifies
On the Dependabot path, a pull request SHALL qualify only when every dependency its commits' Dependabot metadata names
is updated by a minor or patch version, judged from the version numbers and agreeing with Dependabot's own update
type when it gives one. A major update, missing or unreadable metadata, or versions that can't be compared SHALL fail
the condition.

#### Scenario: A patch update
- **WHEN** pydantic goes from 2.14.3 to 2.14.4, and Dependabot calls it `semver-patch`
- **THEN** the condition holds

#### Scenario: A major update
- **WHEN** typescript goes from 6.0.3 to 7.0.2
- **THEN** it isn't queued, and the summary names typescript and the major update

#### Scenario: Metadata that disagrees with the versions
- **WHEN** Dependabot calls an update `semver-patch` but its versions differ in the minor number
- **THEN** it isn't queued

#### Scenario: No metadata
- **WHEN** a Dependabot commit has no `updated-dependencies` block
- **THEN** it isn't queued, and the summary says the update can't be read

### Requirement: A 0.y version's minor number counts as minor
When the version a dependency is updated from starts with 0, a change in its second number SHALL count as a minor
update, and a change only after that as a patch update. A change from 0 to 1 or more in its first number SHALL count
as a major update (owner, 2026-12-01).

#### Scenario: A 0.y minor update
- **WHEN** `@astrojs/starlight` goes from 0.42.11 to 0.43.1
- **THEN** it counts as a minor update, and qualifies under every other condition

#### Scenario: Leaving 0
- **WHEN** a dependency goes from 0.9.3 to 1.0.0
- **THEN** it counts as a major update, and isn't queued

### Requirement: On the Dependabot path only dependency versions change
On the Dependabot path, a pull request SHALL qualify only when every file it changes is a dependency manifest or a
lockfile the config lists, and each manifest's only change, read by parsing both its versions, is the version
specifier of a dependency the metadata names. Any other change to a manifest SHALL fail the condition.

#### Scenario: A version specifier in a root manifest
- **WHEN** infrastructure#440 changes `coverage>=7.17.3` to `coverage>=7.17.5` in the root `pyproject.toml`, and
  `uv.lock`
- **THEN** the condition holds

#### Scenario: A tool setting changed too
- **WHEN** a Dependabot pull request's `pyproject.toml` also changes a `[tool.ruff]` setting
- **THEN** it isn't queued

#### Scenario: A dependency added
- **WHEN** a manifest gains a dependency the metadata doesn't name, or loses one
- **THEN** it isn't queued

#### Scenario: A source instead of a version
- **WHEN** a `package.json` dependency's value changes from a version range to a git URL
- **THEN** it isn't queued

#### Scenario: An Actions update
- **WHEN** Dependabot updates `astral-sh/setup-uv` in `.github/workflows/ci.yml`
- **THEN** it isn't queued, because a workflow is neither a manifest nor a lockfile, and is protected

### Requirement: On the Dependabot path the diff check replaces Claude's review
On the Dependabot path, the review condition SHALL NOT apply: Claude's review skips bots' pull requests, and the
path's commit, update and diff conditions, with every required check green, stand in for it (owner, 2026-12-01).

#### Scenario: No review on a Dependabot pull request
- **WHEN** a Dependabot patch update's review result says coverage `unknown`, and every other condition holds
- **THEN** it's queued

### Requirement: On the Dependabot path a version-only manifest isn't protected by a manifest entry
On the Dependabot path, a manifest the diff condition proved to change only named dependencies' version specifiers
SHALL NOT count as protected by a protected entry that is itself a manifest name, such as the root `pyproject.toml`.
Any other protected entry that matches it, and a delivered file, SHALL still count. Off the path, nothing changes.

#### Scenario: Dependabot's version change to a root manifest
- **WHEN** a Dependabot minor update changes only `vitest`'s version range in website's root `package.json`
- **THEN** the root manifest doesn't count as protected

#### Scenario: A version-only manifest under another protected entry
- **WHEN** a Dependabot patch update changes only a version in infrastructure's `scripts/tool/pyproject.toml`
- **THEN** it isn't queued, because `scripts/**` still protects it

#### Scenario: A person's change to a root manifest
- **WHEN** a person's pull request changes only a dependency's version in the root `package.json`
- **THEN** it isn't queued

### Requirement: An update Dependabot gives no update type for is judged from its versions
When Dependabot's metadata names a dependency with no `update-type`, as it does for requirement ranges and indirect
dependencies, the kind SHALL be the largest move among the changed lockfiles' versions of it and the bounds of its
changed manifest specifiers, paired by operator. Dependabot's version SHALL be the lockfile's new version, or with no
lockfile move a bound of every changed specifier. An `update-type` that is present but isn't a semver update type
SHALL still fail the condition.

#### Scenario: An indirect patch update
- **WHEN** website#185 moves fast-xml-parser from 5.12.0 to 5.12.1 in `package-lock.json` only, and its metadata says
  `dependency-type: indirect` with no update type
- **THEN** it counts as a patch update, and the condition holds

#### Scenario: A requirement-range patch update
- **WHEN** troupe#619 changes uv-build's requirement from `>=0.13.8,<0.14` to `>=0.13.10,<0.14`, with no lockfile
  change, and its metadata names version 0.13.10 with no update type
- **THEN** it counts as a patch update, and the condition holds

#### Scenario: A range that widens to a new major
- **WHEN** a requirement with no update type moves from `>=1.2,<2` to `>=1.2,<3`
- **THEN** it counts as a major update, and isn't queued

#### Scenario: Versions that disagree
- **WHEN** Dependabot names version 3.59.0 with no update type, and the lockfile moves the dependency to 3.60.0
- **THEN** it isn't queued, and the summary names both versions

#### Scenario: Nothing to read the kind from
- **WHEN** Dependabot gives no update type, and no changed lockfile or manifest moves the dependency
- **THEN** it isn't queued, and the summary says the update can't be read

#### Scenario: An update type that isn't one
- **WHEN** a dependency's `update-type` is `security`
- **THEN** it isn't queued, and the summary says the update can't be read

### Requirement: A pyproject's build requirements are a dependency list
On the Dependabot path, a `pyproject.toml`'s `[build-system] requires` SHALL be read as a dependency list, like
`[project] dependencies`: a change to it passes the manifest check only when it changes the version specifier of a
dependency the metadata names.

#### Scenario: A build backend's requirement
- **WHEN** troupe#619 changes `uv_build>=0.13.8,<0.14` to `uv_build>=0.13.10,<0.14` in fifteen packages'
  `[build-system] requires`, and Dependabot names uv-build
- **THEN** the manifest check holds for each of them

#### Scenario: A build backend changed
- **WHEN** a Dependabot pull request also changes a `pyproject.toml`'s `build-backend`
- **THEN** it isn't queued

### Requirement: A refused queueing doesn't count as queued
When GitHub refuses to queue a pull request and it isn't in the queue, the evaluator SHALL correct its record of that
head to say the queueing failed and why, and a later run SHALL be free to queue that head again, updating the same
record rather than posting another. If the record can't be corrected, the head SHALL count as queued.

#### Scenario: GitHub refuses the queueing
- **WHEN** GitHub refuses to queue a qualifying pull request, saying a required check is expected
- **THEN** the App's comment for that head says the queueing failed and why, no `auto-merged` label is added, and the
  run is red

#### Scenario: The next run
- **WHEN** a later run finds the same head qualifying, with the App's failed record for it
- **THEN** the pull request is queued, and that comment, not a new one, becomes its "queued" record

#### Scenario: The record can't be corrected
- **WHEN** the queueing is refused and the App's comment can't be changed
- **THEN** the record still says "queued", no later run queues that head, and the run's error says re-queueing it is
  the owner's

#### Scenario: Refused, but in the queue
- **WHEN** the queueing reports an error and the pull request is in the queue all the same
- **THEN** it counts as queued: the record stays "queued" and the `auto-merged` label is added

### Requirement: Only a workflow's newest run reports its checks
A required check SHALL count only from the newest run of its workflow for the head and the pull-request event, as
GitHub enforces when it queues. A check reported only by a run that a newer run of the same workflow has superseded
SHALL count as not yet reported.

#### Scenario: Judged just after being marked ready
- **WHEN** a pull request's draft run of CI reported `check` as skipped, and the run that marking it ready started
  hasn't reported `check` yet
- **THEN** it isn't queued yet: `check` hasn't reported in CI's newest run

#### Scenario: The newest run reports
- **WHEN** the newest run of CI reports `check` as passed on the head
- **THEN** that check counts as passed, whatever an older run reported

### Requirement: claude-plugins protects what its plugins run and what its check trusts
In claude-plugins, auto-merge SHALL treat as protected, besides the defaults: `scripts/**`, the check and its tests;
`.claude-plugin/**`, the catalogue that says where each plugin is fetched from; and any plugin's hooks (`**/hooks/**`)
and MCP servers (`**/.mcp.json`), which run commands on every machine that enables the plugin. A skill's Markdown
SHALL NOT be protected by this (owner, 2026-12-06).

#### Scenario: A change to the catalogue
- **WHEN** a qualifying claude-plugins pull request changes `.claude-plugin/marketplace.json`
- **THEN** it isn't queued

#### Scenario: A plugin's hook
- **WHEN** a claude-plugins pull request adds `plugins/x/hooks/hooks.json`
- **THEN** it isn't queued

#### Scenario: A skill's text
- **WHEN** a claude-plugins pull request changes only a skill's `SKILL.md` and passes every other condition
- **THEN** auto-merge queues it

### Requirement: Release configuration is protected where release-please runs
In each repository that releases with release-please (troupe and claude-plugins), a pull request that changes
`release-please-config.json` or `.release-please-manifest.json` SHALL NOT be queued, because they decide what is
released and at which version.

#### Scenario: claude-plugins' release config
- **WHEN** a claude-plugins pull request changes `release-please-config.json`
- **THEN** it isn't queued

#### Scenario: claude-plugins' release manifest
- **WHEN** a claude-plugins pull request changes `.release-please-manifest.json`
- **THEN** it isn't queued

#### Scenario: troupe's release config
- **WHEN** a troupe pull request changes `release-please-config.json` or `.release-please-manifest.json`
- **THEN** it isn't queued

### Requirement: A merge-queue drop for runner capacity only is re-queued
When the merge queue last removed an open pull request for failed checks, and every run of that merge group has
finished and each that didn't pass did so only for jobs that never got a runner (spec: runner-capacity), and no
other check on the group failed, the evaluator SHALL re-queue it, whoever queued it. It SHALL judge the group's runs itself, from GitHub's API, and SHALL NOT act on
a comment.

#### Scenario: troupe#708's drop
- **WHEN** troupe#708's merge group's CI run failed only because `check (macos-latest, Python 3.14)` never got a
  runner and `check` named it as capacity, `guard` passed and `claude review` was skipped
- **THEN** the next run re-queues #708

#### Scenario: GitHub reports the legs abandoned
- **WHEN** troupe#789's fourth group failed because `check (macos-latest, Python 3.14)` never got a runner, and
  `check` failed saying the legs' result was `abandoned` and naming the leg as capacity
- **THEN** it's re-queued for no runner

#### Scenario: A real failure in the group
- **WHEN** one run of the dropped group has a job that ran and failed, and isn't a flaky leg, beside a leg that never
  started
- **THEN** it isn't re-queued

#### Scenario: A check that isn't a workflow's job failed
- **WHEN** the group lost a leg to capacity, and its DCO check failed
- **THEN** it isn't re-queued

#### Scenario: A group still running
- **WHEN** one run of the dropped group hasn't finished
- **THEN** it isn't re-queued on this run, and a later run judges it again

#### Scenario: Queued by the owner
- **WHEN** the owner queued the pull request by hand, it doesn't pass the safe-PR rule, and its group was dropped for
  capacity only
- **THEN** it's re-queued

#### Scenario: Taken out by a person
- **WHEN** the owner removed the pull request from the queue, rather than the queue removing it for failed checks
- **THEN** it isn't re-queued

#### Scenario: Dropped for a conflict
- **WHEN** the merge queue removed the pull request because it conflicts with main
- **THEN** it isn't re-queued

#### Scenario: A comment claiming a capacity drop
- **WHEN** a pull request has a comment saying it was dropped for runner capacity, but its group's runs show a test
  failure
- **THEN** it isn't re-queued

### Requirement: Only the head that was queued is re-queued
The evaluator SHALL re-queue only when nothing was force-pushed since the queueing and the pull request's commits
(author, date and message) and changes (each file's status, rename, and added and removed lines, context lines
aside) match the dropped merge group's, and SHALL queue that head by its SHA. A draft, a pull request with `hold`,
one that conflicts with main, or one that doesn't match SHALL NOT be re-queued; when it doesn't match, the run's
summary SHALL say so.

#### Scenario: A push after the drop
- **WHEN** a commit is pushed to the pull request after its group was dropped
- **THEN** it isn't re-queued, and queueing the new head is the owner's, or the safe-PR rule's

#### Scenario: An amended commit
- **WHEN** the pull request's last commit is amended after the drop, keeping its message and date but changing a file
- **THEN** it isn't re-queued

#### Scenario: A rebase after the drop
- **WHEN** the pull request is rebased onto a newer main after the drop, changing nothing else
- **THEN** it isn't re-queued, since the head isn't the one that was queued

#### Scenario: Main changed a line beside the change
- **WHEN** infrastructure#561's second group was built on a main that had changed a context line of its patch, and
  its added and removed lines are the pull request's
- **THEN** it matches, and it's re-queued

#### Scenario: Held
- **WHEN** the owner adds `hold` to a pull request whose group was dropped
- **THEN** it isn't re-queued

### Requirement: A head is re-queued at most its cause's cap
The evaluator SHALL re-queue a given head at most 4 times for no runner and at most 2 times for a flaky leg, counted
apart, and SHALL act on each dropped merge group at most once. A group with a flaky leg counts as flaky. Past a
cause's cap it SHALL NOT re-queue for that cause, and re-queueing is the owner's. The safe-PR rule SHALL NOT queue a
head that has a re-queue record.

#### Scenario: A fifth capacity drop
- **WHEN** a head the App re-queued 4 times for no runner is dropped for no runner again
- **THEN** it isn't re-queued, and the comment says the cap is reached and gives
  `gh pr merge <n> -R <repo> --auto --rebase`

#### Scenario: A third drop
- **WHEN** troupe#789's head, re-queued twice for no runner, is dropped for no runner a third and a fourth time in
  the same outage
- **THEN** it's re-queued each time, 3 of 4 and 4 of 4

#### Scenario: A third flaky drop
- **WHEN** a head the App re-queued twice for a flaky leg is dropped for a flaky leg again
- **THEN** it isn't re-queued, and the comment says the flaky-leg cap is reached and gives the command

#### Scenario: A capacity drop after the flaky cap
- **WHEN** a head past its flaky-leg cap, with no runner re-queues, is dropped for no runner
- **THEN** it's re-queued

#### Scenario: Two runs after one drop
- **WHEN** the evaluator runs twice after one drop, before the queue has picked the pull request up
- **THEN** it's re-queued once

#### Scenario: A dry-run drop, then the switch turns on
- **WHEN** a drop was recorded under `AUTO_MERGE=dry-run`, and the repository's switch is then `on`
- **THEN** that drop isn't re-queued, the safe-PR rule doesn't queue that head either, and the dry-run row counts
  toward its cause's cap

#### Scenario: A record from before causes
- **WHEN** a head's record has rows written before causes were recorded
- **THEN** they count as no runner

#### Scenario: Past the cap, by the safe-PR rule
- **WHEN** a head past a cap qualifies under the safe-PR rule
- **THEN** it isn't queued, and re-queueing it is the owner's

#### Scenario: A real failure after a re-queue
- **WHEN** a head the App re-queued is dropped again because a test failed that isn't a flaky leg
- **THEN** it isn't queued again on that head

#### Scenario: A new push
- **WHEN** a pull request re-queued up to its caps gets a new head
- **THEN** the new head starts with no re-queues counted

### Requirement: A re-queue records what was done
For each head it acts on for a drop that isn't its fault, the App SHALL keep one comment on the pull request,
updated on each drop, saying what it did: re-queued (and which of its cause's cap), the cap reached, or GitHub
refused (and what GitHub said). When it didn't re-queue, the comment SHALL give the command to re-queue by hand. A
refused re-queue SHALL count toward the cap.

#### Scenario: The first re-queue
- **WHEN** a pull request is re-queued for no runner for the first time on its head
- **THEN** its comment says it was re-queued, 1 of 4, and links the dropped group's runs

#### Scenario: GitHub refuses the re-queue
- **WHEN** GitHub refuses to queue the pull request
- **THEN** the comment says so, with GitHub's words and the command, the run is red, and that drop isn't retried

### Requirement: A re-queue follows the repository's switch
The evaluator SHALL re-queue a drop that isn't the pull request's fault only where the repository's `AUTO_MERGE` is
`on`. In `dry-run` it SHALL record that it would have re-queued, in the same comment, and queue nothing. With `off`
it SHALL do nothing.

#### Scenario: Dry-run
- **WHEN** `AUTO_MERGE=dry-run` and a pull request's group was dropped for no runner only
- **THEN** it isn't queued, and its comment says it would have been re-queued

### Requirement: A merge-queue drop for a flaky leg is re-queued
Under the same conditions as a capacity drop, the evaluator SHALL re-queue a group whose every unpassed job either
never got a runner, or failed and passed under the same name in the latest attempt of the same workflow's run on the
pull request's head. Each such failed matrix leg needs another leg of its job passed in the group; a failed job with
no legs counts only beside a leg judged so.

#### Scenario: troupe#771's first drop
- **WHEN** a group's `check (windows-latest, Python 3.14, shard 2/2)`, `check (macos-latest, Python 3.15)` and `check`
  failed, each passed on the pull request's head, and the other `check` legs passed in the group
- **THEN** it's re-queued for a flaky leg

#### Scenario: A leg that failed on the head too
- **WHEN** a leg failed in the group and its same-named job also failed on the pull request's head
- **THEN** it isn't re-queued

#### Scenario: Every leg of the job failed
- **WHEN** every leg of a matrix job failed in the group, though each passed on the head
- **THEN** it isn't re-queued

#### Scenario: A job with no legs failed alone
- **WHEN** a job with no matrix failed in the group, passed on the head, and no leg failed
- **THEN** it isn't re-queued

#### Scenario: The head's run can't be judged
- **WHEN** the head has no finished run of the failed job's workflow, or its jobs can't be read
- **THEN** it isn't re-queued

### Requirement: A re-queue names its cause
The run's line and the App's comment row for each drop it acts on SHALL name the cause: no runner, with the legs
that never got one, whether or not GitHub reported the legs `abandoned`; or a flaky leg, with the legs that failed in
the group and passed on the head.

#### Scenario: A flaky re-queue
- **WHEN** a group is re-queued for a flaky leg
- **THEN** the run's line and the comment's row say "flaky" and name each leg that failed in the group and passed on
  the head

#### Scenario: An abandoned re-queue
- **WHEN** troupe#789's fourth group is re-queued, whose aggregate failed on the legs' result `abandoned`
- **THEN** the row says no runner and names `check (macos-latest, Python 3.14)`
