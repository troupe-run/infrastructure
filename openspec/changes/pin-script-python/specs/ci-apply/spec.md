## REMOVED Requirements

### Requirement: One CI leg runs the coverage and audit gates
**Reason**: it required a Linux guard leg on Python 3.12, which the owner dropped on #455 (2026-12-02): every place
the scripts run is pinned to the supported Python instead (spec: python-pin). OpenSpec can't drop one scenario from a
modified requirement, so the requirement is replaced whole.
**Migration**: "The check job runs the coverage and audit gates", below, keeps every other sentence and scenario
unchanged.

## ADDED Requirements

### Requirement: The check job runs the coverage and audit gates
This repository's `check` job SHALL run on Linux with Python 3.15, and SHALL run the dependency-audit gate (spec:
quality-gates) with the rest of the check, against the base revision of the pull request or merge group it tests. It
SHALL run the coverage gate only when the list names this repository (spec: mutation-testing). The guard's legs SHALL
include Linux with the supported Python (spec: python-pin). A scoped check SHALL NOT run the coverage gate, since its
tests are a subset.

#### Scenario: A ready pull request's check
- **WHEN** a ready pull request changing `scripts/oob.py` is tested
- **THEN** the `check` job runs the full check on Python 3.15, including the complexity and audit gates, against the
  pull request's base, and says coverage isn't measured in this repository

#### Scenario: A scoped check skips coverage
- **WHEN** a pull request changes only `tofu/dns.json`
- **THEN** the `check` job runs the scoped check, its complexity and audit gates, and measures no coverage

#### Scenario: Linux is tested on the supported Python
- **WHEN** a pull request runs the guard's legs
- **THEN** one of them runs on Linux with the supported Python (3.14 today), and none runs on 3.12 or 3.13
