## ADDED Requirements

### Requirement: The step judges the contained run by its own evidence
Each contained run's cgroup SHALL have a name no other run on the runner has, and SHALL be released when it ends,
whatever its result. The step SHALL say how the run ended from that run's own evidence only: another cgroup's lines in
the kernel log, even one whose name begins with this one's, SHALL never count. A run that never started SHALL be
reported as that, with the reason it couldn't start.

#### Scenario: Another run's cgroup ran out of memory
- **WHEN** a run exits non-zero, and the kernel's log since it began has out-of-memory lines for another run's cgroup,
  including one whose name is this run's name with more after it
- **THEN** the step reports this run's own status or signal, not that it ran out of memory

#### Scenario: Two runs in one job
- **WHEN** one job starts several contained runs, one after another, and one of them runs out of memory
- **THEN** every run gets a cgroup of its own and starts, and none is refused because an earlier run's name is taken

#### Scenario: The run never starts
- **WHEN** the cgroup can't be created, so the command never runs
- **THEN** the step fails with a non-zero status, saying the run never started and giving the reason the tool that
  creates it printed, and never says it ran out of memory, was killed by a signal, or exited with a status of its own
