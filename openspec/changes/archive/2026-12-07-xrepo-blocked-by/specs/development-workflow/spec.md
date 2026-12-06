## MODIFIED Requirements

### Requirement: Each everyday gh write has one way to do it
An everyday write SHALL be allowed only through its one way, never also as a GraphQL mutation or another endpoint. Its
one way is its `gh` command, or, for a write `gh` has no command for, the one `gh api` call the allow-list allows. A
refused mutation SHALL be named in the refusal. When the refused mutation or endpoint does a write that has an allowed
way, the fix SHALL name that way and SHALL NOT suggest adding to the allow-list.

#### Scenario: An everyday write sent as a GraphQL mutation
- **WHEN** an agent sends a GraphQL mutation that sets an issue's type (`updateIssueIssueType`), adds a "blocked by"
  link (`addBlockedBy`), adds a sub-issue (`addSubIssue`), edits an issue (`updateIssue`) or comments (`addComment`)
- **THEN** the command is refused, and the fix names the `gh` command that does it, such as
  `gh issue edit <n> --type <name>` or `gh issue comment <n>`

#### Scenario: The same write through gh
- **WHEN** an agent runs `gh issue edit 29 --type Feature` or `gh issue edit 29 --add-blocked-by 63`
- **THEN** the command is allowed

#### Scenario: A refused mutation that gh has a command for
- **WHEN** an agent sends a GraphQL mutation the list doesn't name, such as `addLabelsToLabelable`, and `gh` has an
  allowed command that does the same, here `gh issue edit --add-label`
- **THEN** the command is refused, the message names `addLabelsToLabelable`, the fix names
  `gh issue edit <n> --add-label <name>`, and the fix doesn't suggest asking the owner or adding to the list

#### Scenario: A review reply sent as a GraphQL mutation
- **WHEN** an agent replies in a review conversation with `addPullRequestReviewThreadReply`
- **THEN** the command is refused, the message names `addPullRequestReviewThreadReply`, and the fix names
  `gh api -X POST repos/<owner>/<repo>/pulls/<n>/comments -F in_reply_to=<comment id> -f body=...`

#### Scenario: A review reply sent to the replies endpoint
- **WHEN** an agent sends `gh api -X POST repos/troupe-run/troupe/pulls/186/comments/3012345678/replies -f body=...`
- **THEN** the command is refused, and the fix names
  `gh api -X POST repos/troupe-run/troupe/pulls/186/comments -F in_reply_to=3012345678 -f body=...`

#### Scenario: Some refused mutations have a way and some don't
- **WHEN** an agent sends one GraphQL document with `addComment` and `deleteIssue`
- **THEN** the command is refused, the message names both, and the fix names `gh issue comment <n>` for `addComment`
  and says to ask the owner for the other

#### Scenario: A refused mutation with no allowed gh command
- **WHEN** an agent sends a GraphQL mutation the list doesn't name, and `gh` has no command for it or only an
  owner-only one (`deleteIssue` and `gh issue delete`)
- **THEN** the command is refused, the message names the mutation, and the fix doesn't point to a `gh` command


#### Scenario: A blocked-by link sent to the REST dependencies endpoint
- **WHEN** an agent sends `gh api -X POST repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by -F
  issue_id=<id>`, or the matching `DELETE .../dependencies/blocked_by/<id>`
- **THEN** the command is refused, the fix names
  `gh issue edit 501 -R troupe-run/infrastructure --add-blocked-by <issue URL>` (or `--remove-blocked-by`),
  and the fix doesn't suggest asking the owner or adding to the list

#### Scenario: A blocked-by mutation's fix covers another repository
- **WHEN** an agent sends `addBlockedBy` or `removeBlockedBy` as a GraphQL mutation
- **THEN** the fix names `gh issue edit <n> --add-blocked-by` (or `--remove-blocked-by`) with the blocker as its
  number or, for another repository, its issue URL

## REMOVED Requirements

### Requirement: An agent force-pushes only its own pull request's branch, with a lease on its tip
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: A force-push the guard can't check against GitHub is refused
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: The guard grants an agent's lease push of its own pull request's branch
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: A pull request can't merge while an issue it closes is blocked
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: The merge queue re-checks blocked issues
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: An unreadable dependency fails the blocked-by check
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: A merge group is re-checked as main is
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.

### Requirement: A merge queue's branch push isn't judged as a branch
**Reason**: Moved, word for word, to the `pull-requests` capability (#503; a slice of #353, owner 2026-12-07).
**Migration**: None: the requirement is unchanged in `pull-requests`.
