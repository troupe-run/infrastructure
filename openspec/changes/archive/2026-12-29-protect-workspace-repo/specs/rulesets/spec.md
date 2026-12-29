# Spec Delta

## MODIFIED Requirements

### Requirement: Each repository requires its own checks
Each repository with a `main` ruleset SHALL require the checks that run on its pull requests:
- `infrastructure`: its CI check, its `guard tests` check, the `guard` check, DCO, and its pull request's plan;
- `troupe`: its CI `check`, not its legs, the `guard` check and DCO;
- `website`: its CI test and the `guard` check, and not DCO (owner, 2026-10-16);
- `claude-plugins`: its CI `check`, the `guard` check and DCO;
- `workspace`: DCO alone.

The required names SHALL be declared in one place.

#### Scenario: The declared names match this repository's workflows
- **WHEN** this repository's tests run
- **THEN** they fail if `infrastructure`'s required checks name a job its workflows don't define, or leave out a job
  the list above says is required

#### Scenario: troupe's legs aren't required, their result is
- **WHEN** this repository's tests run
- **THEN** they fail if troupe's required checks leave out `check`, or name any `check (<os>, Python <version>)` leg:
  a skipped matrix job reports under its unexpanded name, so a required leg would never report on a push that skips
  them

#### Scenario: A renamed job can't be merged past
- **WHEN** a pull request renames a required job, so the old name never reports
- **THEN** the pull request can't be merged until the required checks are changed to match, or the owner bypasses
  the rules

#### Scenario: A website pull request needs the guard check
- **WHEN** a pull request into the website's `main` has passed its CI test but its `guard` check has failed or not
  reported
- **THEN** GitHub refuses to merge it, naming the `guard` check

#### Scenario: A website pull request needs no sign-off
- **WHEN** a pull request into the website's `main` has unsigned-off commits and its CI test and `guard` check have
  passed
- **THEN** the merge succeeds

#### Scenario: A skipped guard-tests matrix doesn't block a merge
- **WHEN** a pull request into `infrastructure` changes nothing the guard's tests depend on, so every guard-tests leg
  is skipped
- **THEN** its required checks can all pass, and it can be merged once they do

#### Scenario: A troupe pull request whose legs were skipped can merge
- **WHEN** the latest push to a troupe pull request skips every check leg, and its `check`, `guard` and DCO checks
  have passed
- **THEN** GitHub shows the pull request as mergeable

#### Scenario: A failed troupe leg blocks the merge
- **WHEN** any check leg on a troupe pull request's latest commit has failed
- **THEN** its `check` fails, and GitHub refuses to merge it, naming `check`

#### Scenario: A claude-plugins pull request needs its CI check
- **WHEN** a signed-off pull request into claude-plugins's `main` has passed `guard`, DCO and the review, but its
  `check` has failed or not reported
- **THEN** GitHub refuses to merge it, naming `check`

#### Scenario: claude-plugins's declared checks
- **WHEN** `tofu/required-checks.json` is read
- **THEN** claude-plugins requires exactly `check`, `guard (workflow rules)` and `claude review completed` from
  GitHub Actions, and `DCO` from the dco App

### Requirement: Each repository that takes pull requests merges through the queue
Each repository whose `main` takes pull requests (troupe, infrastructure, website, claude-plugins and workspace) SHALL
have its merge queue turned on. A product repository's switch SHALL go on only once every check it requires runs on
merge groups on its `main`, since its CI workflows live in that repository and this one's tests can't read them.

#### Scenario: Each repository's ruleset has the queue
- **WHEN** the `protect main` ruleset of troupe, infrastructure, website, claude-plugins or workspace is read
  from GitHub
- **THEN** it has the merge queue rule, merging by rebase, and the plan shows no difference

#### Scenario: A product repository's next pull request lands through its queue
- **WHEN** the owner merges a pull request in troupe, website or claude-plugins after its queue is turned on
- **THEN** the pull request joins the queue, every check that repository requires reports on the merge group, and
  `main`'s new head is the commit the queue tested

#### Scenario: A product repository's CI doesn't run on merge groups
- **WHEN** the workflow defining one of troupe's or website's required checks, on that repository's `main`, isn't
  triggered by `merge_group` or narrows what it runs there
- **THEN** that repository's switch stays off until a pull request there fixes the workflow

#### Scenario: claude-plugins's first pull request lands through its queue
- **WHEN** the owner merges a signed-off pull request in claude-plugins after the guard is delivered there
- **THEN** it joins the queue, `check`, `guard (workflow rules)`, `claude review completed` and `DCO` each report on
  the merge group, and `main`'s new head is the commit the queue tested

### Requirement: Pull requests merge only when every review conversation is resolved
On troupe, infrastructure, website, claude-plugins and workspace, a pull request into `main` SHALL NOT be mergeable,
or join the merge queue, while any review conversation on it is unresolved, whoever opened it. The owner's
pull-request bypass SHALL still merge past it. The setting SHALL be declared once, in the repository module.

#### Scenario: An open finding
- **WHEN** a pull request's required checks have passed but a conversation the review opened is unresolved
- **THEN** GitHub refuses to merge it or add it to the merge queue

#### Scenario: Every conversation resolved
- **WHEN** every conversation on a pull request is resolved and its required checks have passed
- **THEN** it can be merged, through the queue where the repository has one

#### Scenario: The owner bypasses
- **WHEN** an org owner merges a pull request with an open conversation, choosing to bypass the rules
- **THEN** the merge succeeds

#### Scenario: The setting is turned off on GitHub
- **WHEN** someone turns off conversation resolution in a repository's `main` ruleset on GitHub
- **THEN** the next plan shows the difference, and an apply restores it

### Requirement: Each queue's builds and wait fit the org's shared runners
Each repository whose queue is on SHALL declare, in one place, how many queued pull requests its queue tests at once
and how long it waits for a required check to report. They SHALL be sized so that an entry's checks, including the
wait for runners shared across the org, report within the wait. troupe's and infrastructure's queues SHALL test 2
entries at once and wait 120 minutes; website's, claude-plugins's and workspace's SHALL test 5 and wait 60.

#### Scenario: troupe's and infrastructure's rulesets read their limits
- **WHEN** the `protect main` ruleset of troupe or infrastructure is read from GitHub
- **THEN** its merge queue builds at most 2 entries at once, waits 120 minutes for a check, merges at most 5 entries
  together, and the plan shows no difference

#### Scenario: website's ruleset keeps its limits
- **WHEN** website's `protect main` ruleset is read from GitHub
- **THEN** its merge queue builds at most 5 entries at once and waits 60 minutes for a check, and the plan shows no
  difference

#### Scenario: claude-plugins's ruleset has website's limits
- **WHEN** claude-plugins's `protect main` ruleset is read from GitHub
- **THEN** its merge queue builds at most 5 entries at once and waits 60 minutes for a check, and the plan shows no
  difference

#### Scenario: A third queued pull request on troupe waits its turn
- **WHEN** three pull requests are queued on troupe at once
- **THEN** the queue runs checks on the first two entries only, and starts the third's when one of them leaves the
  queue

## ADDED Requirements

### Requirement: workspace requires DCO alone
workspace SHALL require the `DCO` check, posted by the DCO App, and no other. It runs no workflow, so a check that one
would post could never report there.

#### Scenario: A signed-off pull request lands through the queue
- **WHEN** a signed-off pull request into workspace's `main` is merged
- **THEN** it joins the queue, `DCO` reports on the merge group although Actions is off, and `main`'s new head is the
  commit the queue tested

#### Scenario: A commit has no sign-off
- **WHEN** a pull request into workspace's `main` has a commit with no sign-off
- **THEN** its `DCO` check fails, and GitHub refuses to merge it, naming `DCO`

#### Scenario: A workflow's check is required
- **WHEN** a change makes workspace require a check that GitHub Actions posts
- **THEN** `scripts/check.py` fails

### Requirement: A repository that takes pull requests declares its checks and its queue
`scripts/check.py` SHALL fail, naming the repository, when a repository whose `main` takes pull requests has no required
checks declared, doesn't use the ones declared for it, or has its merge queue off. It SHALL fail too when checks are
declared for a repository whose `main` doesn't take pull requests.

#### Scenario: A repository is protected with no required checks
- **WHEN** a change gives a repository the pull-request ruleset and declares no required checks for it
- **THEN** `scripts/check.py` fails, naming the repository and the file to add it to

#### Scenario: A repository is protected with its queue off
- **WHEN** a change gives a repository the pull-request ruleset and doesn't turn its merge queue on
- **THEN** `scripts/check.py` fails, naming the repository
