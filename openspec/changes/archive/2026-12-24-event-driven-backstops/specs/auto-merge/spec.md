## MODIFIED Requirements

### Requirement: The evaluator runs on events and on a backstop
The evaluator SHALL run when a CI, `guard` or review run that can change a verdict completes, when DCO's check suite
completes, or when a pull request's `hold` label changes, in troupe, infrastructure, website or claude-plugins. A
15-minute schedule SHALL be the net for what no event reports, which GitHub may start hours late or not at all. Each
run SHALL judge every open pull request in those four repositories.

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

## ADDED Requirements

### Requirement: DCO's check suite completing starts the evaluator
A completed check suite SHALL start the evaluator only when the DCO App made it, in infrastructure directly and in
troupe and claude-plugins through the dispatcher. The choice SHALL be made from the event, before a job starts. The
run SHALL use the default branch's copy of the workflow, read nothing else from the event, and check out no pull
request's code.

#### Scenario: DCO finishes after CI
- **WHEN** CI passes on a ready infrastructure pull request at 10:00 and DCO's check suite completes at 10:02
- **THEN** the evaluator runs after 10:02 and judges the pull request with DCO's result, without waiting for the
  schedule

#### Scenario: DCO finishes in troupe
- **WHEN** DCO's check suite completes on a troupe pull request
- **THEN** troupe's dispatcher starts the evaluator

#### Scenario: Another App's check suite
- **WHEN** a check suite made by any App other than DCO completes
- **THEN** the evaluator doesn't run for it, and no dispatcher job starts

#### Scenario: A fork's pull request
- **WHEN** DCO's check suite completes on a pull request from a fork
- **THEN** the evaluator runs main's files with its own environment's token, reads the pull request only through the
  API, and the pull request isn't queued, since it isn't from the same repository
