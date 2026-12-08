# guard-overrides Specification

## Purpose

How a person lets one refused action through the guard: an override granted outside an agent's tool calls, scoped
to the worktree and branch it was granted in, used once and logged, and kept out of agents' reach. The rules it
excuses are `development-workflow`'s.

## Requirements

### Requirement: Overrides are granted by a person and recorded
A refused action SHALL be allowed only through an override that a person grants outside the agent's own tool calls.
The override names the rule and a reason, applies to one action in the worktree and on the branch it was granted in,
and is appended to a local override log. An agent SHALL NOT be able to grant itself an override.

#### Scenario: An owner-granted override
- **WHEN** a person grants an override for a rule with a reason, and the matching action is then attempted
- **THEN** that one action is allowed, and the log records the time, rule, reason and who granted it

#### Scenario: An override is used once
- **WHEN** a second matching action follows an override that has already been used
- **THEN** it is refused as usual

#### Scenario: An agent tries to grant itself an override
- **WHEN** an agent tries to create an override, through a command or by editing the override's files
- **THEN** the attempt is refused

### Requirement: An override applies only where it was granted
An override SHALL be used only by an action in the same worktree, on the same branch, as its grant. An action in
another worktree of the same repository SHALL neither use it nor use it up. The grant SHALL say which worktree and
branch it applies to, and the log SHALL record both.

#### Scenario: A commit in another worktree is still checked
- **WHEN** a person grants a `commit-checks` override in one worktree of a repository, and a commit whose check fails
  is made in a second worktree of the same repository
- **THEN** the second commit is refused as usual
- **AND** the override is still pending in the first worktree, and the next such commit there is allowed

#### Scenario: The grant says where it applies
- **WHEN** a person grants an override
- **THEN** the message names the rule, the worktree's path and the branch it applies to

#### Scenario: A hook judges the worktree it runs in
- **WHEN** a commit is made in a second worktree from a session whose project is the first, which has a pending
  override
- **THEN** the commit is judged in the second worktree, and the first's override is neither used nor used up

#### Scenario: The log records where it was used
- **WHEN** an override is used
- **THEN** its log line records the worktree and the branch, as well as the time, rule, reason, who granted it and
  what it let through
- **AND** the log is the repository's one shared log, whichever worktree used it

### Requirement: An override that doesn't match is refused and named
When a pending override for the refused rule was granted on another branch, or in a worktree at another path, the
action SHALL be refused as usual, the refusal SHALL say where the override was granted, and the override SHALL stay
pending. A pending override that doesn't record its worktree and branch SHALL never be used, and the refusal SHALL
say to grant it again.

#### Scenario: The branch moved since the grant
- **WHEN** an override is granted on branch `a`, the worktree switches to branch `b`, and the refused action follows
- **THEN** the action is refused, the message names branch `a` as where the override applies, and the override is not
  used up

#### Scenario: An override granted before overrides were scoped
- **WHEN** a pending override records no worktree or branch, and an action its rule refuses is attempted
- **THEN** the action is refused, and the message says the override doesn't say where it applies and must be granted
  again

#### Scenario: A rebase keeps the branch
- **WHEN** an override is granted on branch `a`, and the refused action happens during a rebase of `a`
- **THEN** the override is used, because the guard reads the branch from the rebase in progress

### Requirement: The repository's git directory isn't edited from a session
An agent's file edit SHALL be refused when its target is inside the repository's git directory, from the main
checkout or from any linked worktree, wherever that directory lies.

#### Scenario: Editing the shared git directory from a linked worktree
- **WHEN** a session in a linked worktree edits a file under the main checkout's `.git/`
- **THEN** the edit is refused under `guard-tamper`

#### Scenario: Editing override files from anywhere
- **WHEN** a session edits a file whose path has the override directory as a part, from inside a git directory or
  in another repository
- **THEN** the edit is refused under `guard-tamper`

#### Scenario: Naming the git directory in another case
- **WHEN** a session edits `.GIT/config` on a case-insensitive volume
- **THEN** the edit is refused under `guard-tamper`
