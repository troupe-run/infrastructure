## RENAMED Requirements

- FROM: `### Requirement: troupe, infrastructure and website merge through the queue`
- TO: `### Requirement: Each repository that takes pull requests merges through the queue`

## MODIFIED Requirements

### Requirement: Each repository requires its own checks
Each repository with a `main` ruleset SHALL require the checks that run on its pull requests:
- `infrastructure`: its CI check, its `guard tests` check, the `guard` check, DCO, and its pull request's plan;
- `troupe`: its CI `check`, not its legs, the `guard` check and DCO;
- `website`: its CI test and the `guard` check, and not DCO (owner, 2026-10-16);
- `claude-plugins`: its CI `check`, the `guard` check and DCO.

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

### Requirement: Each repository receiving the review requires that it completed
troupe, infrastructure, website and claude-plugins SHALL each require `claude review completed`, the review
workflow's check that the review of a pull request's head completed (spec: pr-review), and none of the review
workflow's other jobs. It SHALL be declared with the other required checks.

#### Scenario: A pull request whose last review didn't complete
- **WHEN** a pull request into troupe, infrastructure, website or claude-plugins has passed every other required
  check, but the last review of its head was cancelled
- **THEN** GitHub refuses to merge it, naming `claude review completed`

#### Scenario: The declared names match the delivered review workflow
- **WHEN** this repository's tests run
- **THEN** they fail if a repository receiving `claude-review.yml` doesn't require `claude review completed`, or any
  repository requires another of its jobs

### Requirement: Each repository that takes pull requests merges through the queue
Each repository whose `main` takes pull requests (troupe, infrastructure, website and claude-plugins) SHALL have its
merge queue turned on. A product repository's switch SHALL go on only once every check it requires runs on merge
groups on its `main`, since its CI workflows live in that repository and this one's tests can't read them.

#### Scenario: Each repository's ruleset has the queue
- **WHEN** the `protect main` ruleset of troupe, infrastructure, website or claude-plugins is read from GitHub
- **THEN** it has the merge queue rule, merging by rebase, and the plan shows no difference

#### Scenario: A product repository's next pull request lands through its queue
- **WHEN** the owner merges a pull request in troupe or website after its queue is turned on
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
On troupe, infrastructure, website and claude-plugins, a pull request into `main` SHALL NOT be mergeable, or join the
merge queue, while any review conversation on it is unresolved, whoever opened it. The owner's pull-request bypass
SHALL still merge past it. The setting SHALL be declared once, in the repository module.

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
