# Design

## Context

`run_contained`, between `# containment: begin` and `# containment: end` in both mutation workflows, runs a command
under `sudo systemd-run --scope --unit=<unit>`, then `unshare`, `setsid` and `setpriv`, and an init `bash` that
restores the step's environment and runs the command. On a non-zero status it greps `journalctl -k` since the run
began for the unit as a substring and "oom", and reports out of memory, a signal, or the status, in that order. A test
keeps the two workflows' blocks identical. The contained tests run the block on CI's Linux check leg, one after
another in one job, so `GITHUB_RUN_ID` and `GITHUB_JOB` are the same for all of them.

What the kernel logs for a cgroup v2 memory kill (Ubuntu 24.04's runners): `… invoked oom-killer: …` and `Memory
cgroup out of memory: Killed process <pid> (<comm>) …`, which don't name the cgroup, and the one line that does:
`oom-kill:constraint=CONSTRAINT_MEMCG,…,oom_memcg=/system.slice/<unit>.scope,task_memcg=/system.slice/<unit>.scope,task=<comm>,pid=<pid>,uid=<uid>`.
The `Memory cgroup stats for /system.slice/<unit>.scope:` line names it too. A scope whose processes were
OOM-killed ends `failed` with result `oom-kill`, and systemd keeps a failed unit loaded until `systemctl
reset-failed`. That's how one test's scope still held `…-6129` when the next test asked for it.

## Goals / Non-Goals

**Goals:**
- The class, not the instance: no contained run can take another's name, read another's lines, or have a failure to
  start read as an outcome of the run, on CI's tests or a real run.
- The verdict logic testable on every OS, with journal text and a stand-in `sudo`, as the sampler's journal capture is.

**Non-Goals:**
- The exit trap's journal capture (`journal-<repository>.log`). It keeps every `mutation-*.scope` line since the step
  began, as evidence for a reader, and judges nothing; the step runs one contained run, so its lines are that run's.
- Retrying a run that never started. A failure to start is a fault in the runner or the block, and should fail loudly.

## Decisions

### D1. The unit's last part is a UUID from the kernel

`mutation-${GITHUB_RUN_ID:-local}-${GITHUB_JOB:-job}-<uuid>`, the UUID read from `/proc/sys/kernel/random/uuid`
(random, version 4). The run id and job stay first, so a reader of the journal can still tell which run a scope was.

- *`$RANDOM` with a retry on "already loaded":* still a name drawn from 32,768, and the retry would have to tell that
  error from every other start failure by its wording.
- *The shell's pid with a per-call counter* (the issue's other example): unique within one shell, but each test runs
  the block in a new `bash`, pids are reused across them, and a failed scope from an earlier pid stays loaded.
- *No `--unit`, letting systemd pick `run-u<n>.scope`:* unique, but the block needs the name for the journal check
  and systemd-run `--scope --quiet` doesn't print it.

The file exists wherever `systemd-run` does (Linux), which is the only place the block runs.

### D2. The scope is collected when it ends, failed or not

`-p CollectMode=inactive-or-failed` on the `systemd-run`. systemd then unloads the scope as soon as it stops, whatever
its result, so a failed run leaves no unit behind. With D1 a name can't collide anyway; this removes the leftover
units that made the collision fatal, and keeps a runner (or a long CI job) from collecting failed scopes.

- *`sudo systemctl reset-failed <unit>` after the run:* a second privileged call, skipped whenever the step dies
  before it.

The out-of-memory verdict doesn't read the unit's state (D3), so unloading it loses nothing the block uses.

### D3. A line is the run's own when one of its fields is the unit's full name

A function of its own, `scope_ran_out_of_memory <unit>.scope`, reads journal text on stdin and succeeds only when a
line mentions OOM (case-insensitive `oom`, as now) and, split on `=`, `/`, `,`, `:` and whitespace, has a field equal
to the scope's name. So `oom_memcg=/system.slice/mutation-1-check-612.scope` doesn't match `…-6129.scope`, nor
`…-612.scope.d`, nor a name inside a word. It's `awk`, with the name passed by `-v`, so no character in a job name is
read as a pattern.

- *`grep -w`:* its word characters are letters, digits and `_`; `-` and `.` end a word, so `…-612` matches in
  `…-612-x.scope`. The issue's "as a whole word" is meant as the whole name, which a field comparison gives exactly.
- *`systemctl show -p Result <unit>` = `oom-kill`:* exact by construction, but needs the unit kept loaded (against
  D2) and a reset afterwards, and can't be exercised off Linux.

### D4. "Never started" is known from inside, and its reason is systemd-run's stderr

The init `bash` creates a marker file once it has restored the environment, before it runs the command:
`bash -c 'source "$1"; : > "$2"; shift 2; "$@"; exit $?' restore "$saved" "$started" "$@"`. The saved environment,
the marker and the captured stderr live in one `mktemp -d` directory, removed after the verdict. On a non-zero status
with no marker, nothing of the command ran, so the step reports `::error::the mutation run never started: <reason>`
and returns the status it got; the out-of-memory, signal and status messages are only for a run that started. A
failure in `unshare`, `setsid` or `setpriv` is a failure to start too, and reported the same way.

The reason is what was written to stderr: `systemd-run`'s stderr goes through `tee` into the directory, and on to the
step's stderr as before. Since the command never ran, everything in the file came from `sudo`, `systemd-run` or the
wrappers. Its lines are joined with `; ` into the one-line annotation; empty, the message says so.

- *Pass the original stderr down on another descriptor and capture only the wrappers':* sudo closes every descriptor
  above 2 (`closefrom`), so the command couldn't get it back.
- *Name no reason, and point to the log above:* the issue asks for systemd-run's error in the report, and an
  annotation is read without the log.

The pipeline is `{ sudo systemd-run … 2>&1 >&3 3>&- | tee -a "$err" >&2 || status=${PIPESTATUS[0]}; } 3>&1`, so
the status is `sudo`'s, not `tee`'s, stdout and stdin are untouched, and the shell has waited for `tee` before the file
is read (checked with bash 3.2 and 5.3).

### D5. The containment tests get a file of their own

`scripts/tests/test_mutation_workflows.py` is 46,826 bytes; the size gate blocks a file over 49,152 from growing. The
containment section (the block's shape, `can_contain`, `CONTAINED`, the contained tests and the init's `state_of`)
moves whole to `scripts/tests/test_mutation_containment.py`, with the new tests, importing `SCHEDULED`, `PR`,
`step_script` and the sampler's markers from the original. It carries the same pytest markers.

## Risks / Trade-offs

- [The run's stderr now passes through `tee`, so it's a pipe, and the whole of it is copied to a temporary file] → It
  was already a pipe under the runner; the run's stderr is small next to the disk, and the file is removed at the end.
  The command's stdin and its SIGINT disposition are unchanged, which the existing test checks.
- [stdout and stderr may interleave differently in the log] → Each still reaches the log whole and in its own order.
- [The kernel changes the OOM line's format] → The match needs only some field to be the scope's name, wherever it
  sits. The contained out-of-memory test runs against the real kernel on CI and fails if the line stops naming it.
- [`CollectMode` on a scope with an older systemd] → It has been a unit property since systemd 236; the runners have
  255, and the contained tests run there.

## Migration Plan

None beyond the delivery: the scheduled workflow takes effect on merge; `mutation-pr.yml` reaches the repositories
`scripts/mutation.json` lists with the next approved delivery plan. Rollback is reverting the commit.
