## MODIFIED Requirements

### Requirement: Advisories no gate blocks on are reported weekly
Each governed repository SHALL audit all of its lock files once a week on `main`, and SHALL keep one open issue that
lists every advisory found (any severity, with or without a fix), opened when there are advisories, updated in place
while there are, and closed when there are none. It SHALL never open a second one. The issue SHALL be on the troupe
roadmap board.

#### Scenario: Advisories found
- **WHEN** the weekly audit finds advisories and no report issue is open
- **THEN** it opens one listing each advisory's package, version, severity and fixed version, and adds it to the board

#### Scenario: Still there next week
- **WHEN** the weekly audit finds advisories and the report issue is open
- **THEN** it updates that issue's list, and opens no other

#### Scenario: All clear
- **WHEN** the weekly audit finds no advisories and the report issue is open
- **THEN** it closes the issue with a comment saying the audit found none

#### Scenario: A second run straight after the first
- **WHEN** a run opens the report issue, and another run finds advisories before GitHub's search index lists that
  issue
- **THEN** the second run finds the issue the first opened, updates it, and opens no other, because the lookup reads
  the repository's open issues directly rather than through a search index
