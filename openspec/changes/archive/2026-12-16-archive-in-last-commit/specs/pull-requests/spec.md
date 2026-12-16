## ADDED Requirements

### Requirement: A change is archived in its last implementation commit
`docs/pull-requests.md`, this repository's CLAUDE.md and `openspec/config.yaml`'s context SHALL say that,
once the review of the last push leaves nothing open, the change is archived into the last implementation commit
(amended, not a commit of its own) and lease-pushed before the pull request is marked ready. A finding on that push
SHALL be fixed in the commit it belongs to, leaving the archive in place.

#### Scenario: The review is clean
- **WHEN** the review of a draft's last push leaves no must-fix or decision open, following the workflow docs
- **THEN** the agent archives the change, amends the archive into the last commit, lease-pushes it, and marks the
  pull request ready once the review of that push is clean

#### Scenario: The archive push draws a finding
- **WHEN** the review of the push carrying the archive raises a must-fix in a file an earlier commit changed
- **THEN** the docs say to fold the fix into that commit, and the archive stays in the last commit

#### Scenario: The guard accepts the archive in the last commit
- **WHEN** a commit on branch `x` both changes code and moves the change `x`, every task ticked, into
  `openspec/changes/archive/`
- **THEN** no guard rule refuses it for holding both
