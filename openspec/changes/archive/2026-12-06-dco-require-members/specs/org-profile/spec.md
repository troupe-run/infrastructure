# Spec Delta

## ADDED Requirements

### Requirement: The DCO configuration exempts no one from the sign-off
The org's DCO configuration SHALL require the `Signed-off-by` trailer on every commit, members' signed commits
included, so a commit without one fails DCO on the pull request rather than passing there and failing in the merge
queue, which rebuilds each commit unsigned. A configuration that exempts members SHALL fail the repository's check.

#### Scenario: A member's commit has no sign-off
- **WHEN** a member of troupe-run opens a pull request, in a repository that requires `DCO`, with a signed commit
  that has no `Signed-off-by` trailer
- **THEN** DCO fails on the pull request, before it can be queued

#### Scenario: The exemption comes back
- **WHEN** the DCO configuration is changed to exempt members
- **THEN** the repository's check fails, naming the setting
