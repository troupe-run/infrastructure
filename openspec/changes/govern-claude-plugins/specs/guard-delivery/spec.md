## REMOVED Requirements

### Requirement: The guard is delivered to troupe and the website
**Reason**: claude-plugins receives the guard too (#494), so the requirement that names its targets is replaced by
"The guard is delivered to troupe, the website and claude-plugins", which keeps its rule and its scenarios.
**Migration**: none; the new requirement says the same for three targets.

## ADDED Requirements

### Requirement: The guard is delivered to troupe, the website and claude-plugins
The guard SHALL be delivered to `troupe`, `website` and `claude-plugins`, and to no other repository. This repository
is governed too, as the guard's source. The list of repositories that receive it SHALL be declared in one place.

#### Scenario: Every governed repository receives the guard
- **WHEN** the managed state is read after an apply
- **THEN** `troupe`, `website` and `claude-plugins` each hold every delivered file with its source content, and no
  other repository holds any

#### Scenario: The website's delivered list names its files
- **WHEN** the website's `.github/guard-delivery.json` is read
- **THEN** it names this repository as the source and lists exactly the files delivered to it

#### Scenario: claude-plugins's check sees what was delivered
- **WHEN** the guard has been delivered to claude-plugins and its `scripts/check.py` runs
- **THEN** it finds `.github/guard-delivery.json` and the quality-gate measures together, leaves every delivered file
  out of its own complexity and size gates, and passes on the delivered `main`

#### Scenario: claude-plugins gets no mutation report
- **WHEN** what claude-plugins receives is read from the delivery's locals
- **THEN** it holds the guard's files and its list, and none of the pull request mutation report's files, since
  `scripts/mutation.json` doesn't name it

## MODIFIED Requirements

### Requirement: The quality-gate module is delivered with the guard's files
The module that measures the quality gates (spec: quality-gates) SHALL be one of the delivered files, so every
governed repository measures coverage, complexity and advisories the same way. Each repository's
`quality-gates.toml` SHALL NOT be delivered: its thresholds and baselines are its own.

#### Scenario: The gate module reaches troupe and website
- **WHEN** a change to `scripts/quality_gates.py` is merged here and its plan applied
- **THEN** troupe, website and claude-plugins each get a delivery commit with the new content, and their delivered
  lists name it

#### Scenario: A repository's thresholds stay its own
- **WHEN** website's `quality-gates.toml` sets a different complexity limit from this repository's
- **THEN** no plan shows a change to it, and website's check uses its own limit
