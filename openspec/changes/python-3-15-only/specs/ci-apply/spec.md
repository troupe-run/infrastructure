## MODIFIED Requirements

### Requirement: The check job runs the coverage and audit gates
This repository's `check` job SHALL run on Linux with the newest supported Python (spec: python-pin),
and SHALL run the dependency-audit gate (spec: quality-gates) with the rest of the check, against the base revision
of the pull request or merge group it tests. It SHALL run the coverage gate only when the list names this repository
(spec: mutation-testing). The guard's legs SHALL cover Linux on each supported version the `check` job doesn't. A
scoped check SHALL NOT run the coverage gate, since its tests are a subset.

#### Scenario: A ready pull request's check
- **WHEN** a ready pull request changing `scripts/oob.py` is tested
- **THEN** the `check` job runs the full check on Python 3.15, including the complexity and audit gates, against the
  pull request's base, and says coverage isn't measured in this repository

#### Scenario: A scoped check skips coverage
- **WHEN** a pull request changes only `tofu/dns.json`
- **THEN** the `check` job runs the scoped check, its complexity and audit gates, and measures no coverage

#### Scenario: Linux is tested on the supported Python
- **WHEN** a pull request runs the guard's legs with 3.15 the one supported Python
- **THEN** the `check` job tests Linux on 3.15, no guard leg runs on Linux, and none runs on 3.14; during a transition
  to 3.16, the `check` job runs on 3.16 and a guard leg tests Linux on 3.15
