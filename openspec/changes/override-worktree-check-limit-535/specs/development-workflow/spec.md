# Spec Delta

## MODIFIED Requirements

### Requirement: Checks pass before a commit
A commit SHALL be refused unless the repository's full check (`scripts/check.py`) passes on the work being
committed. The exception: when the repository declares which paths need no check and which need only named scopes of
it, and every staged path is declared, the commit needs only what those paths need. What runs is announced.

#### Scenario: A failing check
- **WHEN** a contributor commits while a gate fails
- **THEN** the commit is refused and the message names the failing gate

#### Scenario: The check is never silent and never endless
- **WHEN** the check, or a scope of it, runs before a commit
- **THEN** it is announced before it starts, and its output appears as it runs
- **AND** if it is still running after a set timeout (default 30 minutes, defined in one place), it is stopped
  and the commit is refused with a message naming the timeout

#### Scenario: A passing check on a large change commits without an override
- **WHEN** a full check that passes takes longer than 10 minutes but less than the timeout
- **THEN** the commit goes ahead, with no override

#### Scenario: Only skipped paths are staged
- **WHEN** the repository's `scripts/check-paths.toml` skips `openspec/**`, and a commit stages only files under
  `openspec/`, including a change moved into `openspec/changes/archive/`
- **THEN** no check runs, and the commit goes ahead if the other commit rules are met
- **AND** the guard says the check was skipped, naming the skipped paths and `scripts/check-paths.toml`

#### Scenario: Only one scope's paths are staged
- **WHEN** the declaration has a scope `docs` covering `docs/**` and skips `openspec/**`, and a commit stages files
  under `docs/`, with or without files under `openspec/`
- **THEN** `scripts/check.py --scope docs` runs instead of the full check, and the guard says so

#### Scenario: Paths in two scopes are staged
- **WHEN** the declaration has scopes `api` and `docs`, and a commit stages a path in each
- **THEN** `scripts/check.py --scope api --scope docs` runs, with the names sorted, instead of the full check

#### Scenario: A path in two overlapping scopes is staged
- **WHEN** the declaration has a scope `blah` covering `path1/**` and `another/**`, and a scope `blech` covering
  `path1/**`, and a commit stages `path1/blah.py`
- **THEN** `scripts/check.py --scope blah --scope blech` runs

#### Scenario: A failing scope
- **WHEN** a scope runs before a commit and one of its gates fails
- **THEN** the commit is refused and the message names the failing gate

#### Scenario: A path the declaration doesn't name is staged
- **WHEN** a commit stages any path that is in neither the skip list nor a scope
- **THEN** the full check runs, as for any commit

#### Scenario: A file moved out of a read path
- **WHEN** the declaration skips `openspec/**`, and a commit moves a file from outside `openspec/` into it
- **THEN** the full check runs, because the file's old path counts as staged too

#### Scenario: No declaration
- **WHEN** the repository has no `scripts/check-paths.toml` staged, and a commit stages only files under `openspec/`
- **THEN** the full check runs, as for any commit

#### Scenario: The declaration itself is staged
- **WHEN** a commit stages `scripts/check-paths.toml`, whatever it declares
- **THEN** the full check runs

#### Scenario: A malformed declaration
- **WHEN** the staged `scripts/check-paths.toml` can't be parsed, has an unknown version, table or key, lists an
  entry that is neither an exact path nor a directory written `dir/**`, has an entry in the skip list that overlaps
  an entry in a scope, or names a scope outside `[a-z][a-z0-9_]*` or with a reserved name (`none`, `full`)
- **THEN** the commit is refused under `commit-checks`, and the message names the file, what's wrong with it and how
  to fix it

#### Scenario: Unstaged changes still refuse a skippable commit
- **WHEN** tracked files have unstaged changes, and the commit stages only skipped paths
- **THEN** the commit is refused for the unstaged changes, as before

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

## ADDED Requirements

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
