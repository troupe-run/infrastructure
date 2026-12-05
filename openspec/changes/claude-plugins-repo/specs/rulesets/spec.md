# Spec Delta

## MODIFIED Requirements

### Requirement: troupe, infrastructure and website merge through the queue
Each repository whose `main` takes pull requests (troupe, infrastructure, website and claude-plugins) SHALL have its
merge queue turned on. A product repository's switch SHALL go on only once every check it requires runs on merge
groups on its `main`, since its CI workflows live in that repository and this one's tests can't read them.
claude-plugins's queue SHALL be on from its creation, since `DCO`, its only required check, reports on merge groups.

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
- **WHEN** the owner merges a signed-off pull request in claude-plugins
- **THEN** it joins the queue, `DCO` reports on the merge group, and `main`'s new head is the commit the queue tested

### Requirement: Each queue's builds and wait fit the org's shared runners
Each repository whose queue is on SHALL declare, in one place, how many queued pull requests its queue tests at once
and how long it waits for a required check to report. They SHALL be sized so that an entry's checks, including the
wait for runners shared across the org, report within the wait. troupe's and infrastructure's queues SHALL test 2
entries at once and wait 120 minutes; website's and claude-plugins's SHALL test 5 and wait 60.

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

### Requirement: claude-plugins requires DCO until it can run its other checks
claude-plugins SHALL require the `DCO` check, declared with the other required checks: it takes a sign-off like troupe
and infrastructure. Its CI check, the `guard` check and `claude review completed` SHALL be added once it holds what
they need to run, since a required check that never reports blocks every pull request.

#### Scenario: A claude-plugins pull request needs a sign-off
- **WHEN** a pull request into claude-plugins's `main` has a commit with no sign-off
- **THEN** its `DCO` check fails, and GitHub refuses to merge it, naming `DCO`

#### Scenario: Only DCO is required for now
- **WHEN** claude-plugins's required checks are read from the declaration
- **THEN** they are exactly `DCO`, posted by the DCO App
