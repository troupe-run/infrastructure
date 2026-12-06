## RENAMED Requirements

- FROM: `### Requirement: The merge App is installed on the three governed repositories`
- TO: `### Requirement: The merge App is installed on the repositories auto-merge judges`

## MODIFIED Requirements

### Requirement: The merge App is installed on the repositories auto-merge judges
The App's installation SHALL select repositories, and SHALL cover exactly troupe-run/troupe, troupe-run/infrastructure,
troupe-run/website and troupe-run/claude-plugins. Its repository list SHALL be confirmed by hand, as for every App
(spec: teams-and-access).

#### Scenario: The merge App is switched to all repositories
- **WHEN** the App's installation is changed to all repositories
- **THEN** the drift check reports it and exits non-zero
