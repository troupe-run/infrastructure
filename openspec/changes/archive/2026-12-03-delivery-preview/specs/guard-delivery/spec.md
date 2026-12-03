## ADDED Requirements

### Requirement: A delivery is checked against each target's main before it's applied
Before a change to delivered files can merge, and again on `main` before its plan is applied, CI SHALL check what
the delivery would write to each target. It SHALL take the target's current `main`, write the delivered contents
over it, remove any delivered file the delivery would drop, and run that target's fast checks there. The run SHALL
fail if any check fails.

#### Scenario: A delivery that breaks a target's tests
- **WHEN** a pull request changes a delivered hook so that a test in troupe that reads delivered files fails on
  troupe's `main` with the new hook in place
- **THEN** the pull request's delivery preview fails, and the pull request can't merge

#### Scenario: A new delivered file that a target's check rejects
- **WHEN** a pull request adds a Python file to the delivered files, and troupe's `main` has a check that fails
  while that file is in place
- **THEN** the delivery preview fails for troupe

#### Scenario: A target moves after the pull request merged
- **WHEN** a pull request's preview passed, and a target's `main` then changed so that the same delivery breaks it
- **THEN** the preview on the push to infrastructure's `main` fails, so the run that `main`'s plan waits for is red

### Requirement: The preview reads what the apply delivers
The delivered contents the preview writes SHALL come from the same declarations the apply reads: each target, each
file and each file's content. No list of delivered files SHALL be kept for the preview.

#### Scenario: A file joins the delivery
- **WHEN** a pull request adds a file to the guard's delivered files
- **THEN** the preview writes that file to every target that receives it, with no other edit

#### Scenario: A target leaves the mutation list
- **WHEN** a pull request removes a target from the repositories the mutation report is delivered to
- **THEN** the preview removes the mutation report's files from that target before running its checks

### Requirement: A target the delivery doesn't change is not checked
When every file the delivery would write to a target already has that content on the target's `main`, and no
delivered file would be removed, the preview SHALL skip that target and say so.

#### Scenario: A pull request that changes no delivered file
- **WHEN** a pull request changes only `tofu/dns.json`
- **THEN** no target's checks run, and the preview passes, saying each target is unchanged

### Requirement: Each target owns its delivery checks behind one entry point
Each guard target SHALL decide its own fast checks and run them from `uv run scripts/check.py --delivery`, run from
its root after the delivered contents are written. The preview SHALL run only that command, and SHALL treat exit 0
as a pass and any other exit as a failure. This repository SHALL keep no list of a target's checks.

#### Scenario: A target changes what it checks
- **WHEN** troupe adds a test that reads a delivered file to what `scripts/check.py --delivery` runs
- **THEN** the next preview runs it, with no change in this repository

#### Scenario: The entry point passes
- **WHEN** a target's `uv run scripts/check.py --delivery` exits 0 on the overlaid checkout
- **THEN** the preview passes for that target

#### Scenario: A delivered behaviour no target test exercises
- **WHEN** a delivery breaks a delivered function that none of a target's own checks reach, such as
  `quality_gates.delivered_paths` in troupe (found by troupe#622)
- **THEN** the preview passes for that target. A passing preview means the target's own checks pass with the
  delivery in place, not that every delivered behaviour was checked. This repository's tests cover the delivered
  files at their source.

### Requirement: A target without the entry point is an error, never a skip
A target that the delivery changes and whose `main` has no `scripts/check.py` SHALL fail the preview, naming the
target and the missing entry point. A `scripts/check.py` that refuses `--delivery` SHALL fail it too, with its
output shown.

#### Scenario: No check.py
- **WHEN** the delivery changes a target whose `main` has no `scripts/check.py`
- **THEN** the preview fails, naming the target and `scripts/check.py --delivery`

#### Scenario: A check.py without --delivery
- **WHEN** a target's `scripts/check.py` exits non-zero with a usage error for `--delivery`
- **THEN** the preview fails for that target, and the log holds the usage error

### Requirement: A preview failure names the target and the entry point
A failed preview SHALL name the target, the command and its exit status, and show the command's output.

#### Scenario: troupe's python-support tests fail
- **WHEN** troupe's python-support tests fail during the preview
- **THEN** the run fails with a message naming troupe and `scripts/check.py --delivery`, and the log holds
  pytest's output
