# Spec Delta

## ADDED Requirements

### Requirement: The guide tells members to sign off where DCO is required
The guide's DCO section SHALL NOT exempt anyone, members of the organisation or their signed commits included, from
the sign-off in a repository that requires it, and SHALL say why: the merge queue rebuilds each commit unsigned, so
DCO checks the trailer there. It SHALL say to add the sign-off with `git commit -s`, not by typing the trailer.

#### Scenario: A member signs their commits
- **WHEN** a member of troupe-run who signs their commits cryptographically reads the guide's DCO section
- **THEN** it tells them their commits still need the sign-off where the repository asks for DCO, because the merge
  queue rebuilds each commit unsigned

#### Scenario: How to add the sign-off
- **WHEN** someone reads how to add the sign-off
- **THEN** the guide names `git commit -s` and says not to type the trailer by hand

#### Scenario: The exemption comes back
- **WHEN** the guide's DCO section says members don't need the sign-off
- **THEN** the repository's check fails
