# Spec Delta

## ADDED Requirements

### Requirement: workspace is licensed Apache-2.0
`workspace` SHALL be published under Apache-2.0, the licence troupe, infrastructure and claude-plugins use, with the
licence's text in its root `LICENSE`. The org's contributing guide SHALL give it that licence.

#### Scenario: GitHub detects workspace's licence
- **WHEN** GitHub's licence API is asked for workspace's licence
- **THEN** it reports `Apache-2.0`, read from `LICENSE` on `main`

#### Scenario: The guide gives workspace another licence
- **WHEN** the contributing guide's row for workspace names a licence other than Apache-2.0
- **THEN** `scripts/check.py` fails

### Requirement: The roadmap board is linked to every protected repository with projects on
The declared links of the org's roadmap board SHALL be exactly the protected repositories that have projects on.
`scripts/check.py` SHALL fail when the two differ, naming each repository that is in one and not the other.

#### Scenario: A protected repository's link is forgotten
- **WHEN** a repository with projects on is protected, and the board's declared links leave it out
- **THEN** `scripts/check.py` fails, naming the repository and the file to add it to

#### Scenario: The board is declared linked to a repository with projects off
- **WHEN** the board's declared links name `.github`, which has projects off
- **THEN** `scripts/check.py` fails, naming `.github`
