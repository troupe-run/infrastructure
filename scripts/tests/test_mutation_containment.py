"""The mutation run is contained: a PID namespace, a session and a cgroup of its own, judged
by its own evidence only (spec: mutation-testing; mutation-container design;
contained-run-unit-names design). Split from test_mutation_workflows.py, which keeps the
workflows' other steps."""

import io
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from test_mutation_workflows import END, PR, SCHEDULED, step_script

pytestmark = [pytest.mark.mutation, pytest.mark.oob, pytest.mark.tofu, pytest.mark.schedules]


RUNS = {
    (SCHEDULED, "Mutate"): (
        "uv run --no-config --no-project --python 3.15 ../infra/scripts/mutation_run.py "
        '"${args[@]}"',
        'uv run --no-sync python ../infra/scripts/mutation_run.py "${args[@]}"',
    ),
    (PR, "Mutate what changed"): (
        'uv run --no-config --no-project --python 3.15 scripts/mutation_pr.py run "$BASE" "$HEAD" '
        "out/pr-report.json",
        'uv run --no-sync python scripts/mutation_pr.py run "$BASE" "$HEAD" out/pr-report.json',
    ),
}


CONTAIN_BEGIN, CONTAIN_END = "# containment: begin", "# containment: end"


def containment_block(path: Path, step: str) -> str:
    script = step_script(path, "mutate", step)
    assert CONTAIN_BEGIN in script, f"{path.name}'s {step!r} step doesn't contain its run"
    return script[script.index(CONTAIN_BEGIN) : script.index(CONTAIN_END) + len(CONTAIN_END)]


def test_both_runs_mutate_in_their_own_namespace_and_cgroup() -> None:
    """A mutant that signals every process (kill -1), or starvation, lost the runner four times;
    the run is contained instead, the same way in both workflows, after the sampler, which stays
    in the step's shell (#345, mutation-container design D2)."""
    blocks = {containment_block(path, step) for path, step in RUNS}
    assert len(blocks) == 1, "the two workflows' containment blocks differ"
    [block] = blocks
    for part in (
        'export -p > "$dir/environment"',
        "systemd-run --scope --quiet --expand-environment=no",
        "-p MemoryMax=",
        "-p MemorySwapMax=0",
        "-p TasksMax=",
        # Released when it ends, even failed, so a run that ran out of memory holds no name (#659).
        "-p CollectMode=inactive-or-failed",
        "/proc/sys/kernel/random/uuid",
        "unshare --pid --fork --mount-proc --kill-child",
        "setsid --wait",
        "setpriv --reuid=",
        "MUTATION_MEMORY_MAX:-12G",
        "MUTATION_TASKS_MAX:-8192",
        "journalctl -k",
    ):
        assert part in block, part
    # Two tests in one job drew the same $RANDOM (#659), and a substring found another scope's
    # lines.
    assert "$RANDOM" not in block
    assert "grep -F" not in block
    for (path, step), lines in RUNS.items():
        script = step_script(path, "mutate", step)
        for line in lines:
            assert f"run_contained {line}" in script, (path.name, line)
            assert f"setsid --wait {line}" not in script, (path.name, "#341's prefix is left", line)
        assert script.index(END) < script.index(CONTAIN_BEGIN), path.name


def can_contain() -> bool:
    """Linux with passwordless sudo and the tools: CI's runners, never a laptop (design D4)."""
    tools = ("sudo", "systemd-run", "unshare", "setpriv", "journalctl")
    if sys.platform != "linux" or any(shutil.which(t) is None for t in tools):
        return False
    return subprocess.run(["sudo", "-n", "true"], capture_output=True, check=False).returncode == 0


def containment_required(env: dict[str, str] | os._Environ[str], platform: str) -> bool:
    """Where the containment tests must run, never skip: GitHub Actions on Linux, CI's check leg,
    whose runner has passwordless sudo and systemd-run (#345)."""
    return env.get("GITHUB_ACTIONS") == "true" and platform == "linux"


@pytest.mark.parametrize(
    ("env", "platform", "required"),
    [
        ({"GITHUB_ACTIONS": "true"}, "linux", True),
        ({"GITHUB_ACTIONS": "true"}, "darwin", False),
        ({}, "linux", False),
        ({"GITHUB_ACTIONS": "false"}, "linux", False),
    ],
)
def test_the_containment_tests_are_required_on_ci_linux_only(
    env: dict[str, str], platform: str, required: bool
) -> None:
    assert containment_required(env, platform) is required


def test_the_containment_tests_run_where_they_must() -> None:
    """They skip without Linux, passwordless sudo and systemd-run. On CI's check leg that would
    make them no tests at all, so it fails here instead."""
    if containment_required(os.environ, sys.platform):
        assert can_contain(), (
            "CI's check leg can't run the containment tests (sudo -n, systemd-run, unshare, "
            "setpriv or journalctl missing): they'd all skip"
        )


CONTAINED = pytest.mark.skipif(
    not can_contain(), reason="needs Linux with passwordless sudo and systemd-run: CI runs this"
)


def run_contained(tmp_path: Path, command: str, **env: str) -> subprocess.CompletedProcess[str]:
    """The block, run in a fresh session of its own, so nothing it does reaches this test."""
    script = "set -euo pipefail\n" + containment_block(SCHEDULED, "Mutate") + "\n" + command + "\n"
    return subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=dict(os.environ) | env,
        capture_output=True, text=True, check=False, timeout=120, start_new_session=True,
    )  # fmt: skip


@CONTAINED
def test_the_contained_run_sees_only_its_own_processes_as_the_runner_with_the_steps_variables(
    tmp_path: Path,
) -> None:
    done = run_contained(
        tmp_path,
        "run_contained bash -c "
        "'echo \"pid=$$ uid=$(id -u) var=$PROBE_VAR path=$PATH\"; ps -e -o pid= | wc -l'",
        PROBE_VAR="kept",
    )
    assert done.returncode == 0, (done.stdout, done.stderr)
    first, count = done.stdout.split("\n")[:2]
    fields = dict(field.split("=", 1) for field in first.split())
    assert fields["pid"] in {"1", "2"}, first
    assert fields["uid"] == str(os.getuid())
    assert fields["var"] == "kept"
    assert fields["path"] == os.environ["PATH"], "sudo's secure path replaced the step's PATH"
    assert int(count) <= 5, f"the run sees {count} processes: not a namespace of its own"


@CONTAINED
def test_a_run_over_its_memory_limit_ends_and_says_it_ran_out_of_memory(tmp_path: Path) -> None:
    done = run_contained(
        tmp_path,
        "run_contained python3 -c 'b = bytearray(512 * 1024 * 1024)'",
        MUTATION_MEMORY_MAX="64M",
    )
    assert done.returncode == 137, (done.returncode, done.stdout, done.stderr)
    assert "::error::the mutation run ran out of memory (MemoryMax 64M)" in done.stdout


@CONTAINED
def test_a_kill_of_every_process_inside_reaches_nothing_outside(tmp_path: Path) -> None:
    """The case #345 is about: a mutant's kill(-1). A process of the same user outside the
    namespace stands in for the runner agent, and survives. Inside, everything but the run's init
    dies; the init (pid 1) is spared, as kill(-1) always spares it, so the run ends normally."""
    sentinel = subprocess.Popen(["sleep", "300"], start_new_session=True)
    try:
        done = run_contained(
            tmp_path, "run_contained bash -c 'sleep 30 & kill -9 -1; wait; echo inside-done'"
        )
        assert sentinel.poll() is None, "kill -9 -1 inside reached a process outside the namespace"
        assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
        assert "inside-done" in done.stdout
    finally:
        sentinel.kill()
        sentinel.wait()


STATE_OF = """
def state_of(pid):
    # None once the process is gone: the open fails (ENOENT), the read fails because it was reaped
    # after the open (ESRCH, ProcessLookupError), or the read comes back empty (#407).
    try:
        with open(f"/proc/{pid}/stat") as stat:
            line = stat.read()
    except (FileNotFoundError, ProcessLookupError):
        return None
    if not line:
        return None
    if ")" not in line:
        raise ValueError(f"/proc/{pid}/stat has no ')' after the name: {line!r}")
    return line.rsplit(")", 1)[1].split()[0]
"""

ORPHAN = (
    STATE_OF
    + """
import os, signal, subprocess, sys, time
start = ["sh", "-c", "sleep 300 >/dev/null 2>&1 & echo $!"]
out = subprocess.run(start, capture_output=True, text=True, check=True).stdout
# Its parent, sh, has exited: it's an orphan, reparented to the namespace's pid 1.
grandchild = int(out)
os.kill(grandchild, signal.SIGKILL)
for _ in range(50):
    state = state_of(grandchild)
    if state is None:
        print("reaped")
        sys.exit(0)
    time.sleep(0.1)
print("left as", state)
sys.exit(1)
"""
)


def state_of_reading(read: Callable[[], str]) -> Callable[[int], str | None]:
    """ORPHAN's `state_of`, with `open` replaced by a stub whose file's `read` calls `read`. The
    function looks `open` up in its own namespace before the builtins, so nothing global changes."""

    class Stat(io.StringIO):
        def read(self, size: int | None = -1) -> str:
            return str(read())

    namespace: dict[str, Any] = {"open": lambda path: Stat()}
    exec(STATE_OF, namespace)  # noqa: S102 (this file's own constant, the code under test)
    state_of: Callable[[int], str | None] = namespace["state_of"]
    return state_of


def vanished_mid_read() -> str:
    raise ProcessLookupError(3, "No such process")


def test_a_process_reaped_between_the_open_and_the_read_counts_as_reaped() -> None:
    """The read of /proc/<pid>/stat fails with ESRCH when the reap lands after the open (#407)."""
    assert state_of_reading(vanished_mid_read)(42) is None


def test_an_empty_read_of_stat_counts_as_reaped() -> None:
    assert state_of_reading(lambda: "")(42) is None


def test_a_stat_line_gives_the_state_letter_even_with_a_paren_in_the_name() -> None:
    assert state_of_reading(lambda: "42 (sl) eep) Z 1 42 42 0 -1\n")(42) == "Z"


def test_a_stat_line_with_no_closing_paren_is_an_error_not_reaped() -> None:
    with pytest.raises(ValueError, match="/proc/42/stat"):
        state_of_reading(lambda: "42 sleep Z 1")(42)


def test_the_runs_init_waits_for_the_command_rather_than_becoming_it() -> None:
    """The restoring bash stays pid 1 of the namespace, so it reaps orphans (#347, design D1)."""
    block = containment_block(SCHEDULED, "Mutate")
    assert """bash -c 'source "$1"; : > "$2"; shift 2; "$@"; exit $?' restore""" in block
    assert 'exec "$@"' not in block


@CONTAINED
def test_the_command_keeps_its_stdin_and_default_sigint(tmp_path: Path) -> None:
    """A backgrounded command would get /dev/null and an ignored SIGINT, inherited by every test
    process (from the review of #360); the init runs it in the foreground instead."""
    script = tmp_path / "signals.py"
    script.write_text(
        "import signal, sys\n"
        "print('sigint', signal.getsignal(signal.SIGINT) is signal.default_int_handler)\n"
        "print('stdin', sys.stdin.read().strip())\n",
        encoding="utf-8",
    )
    block = containment_block(SCHEDULED, "Mutate")
    done = subprocess.run(
        ["bash", "-c", f"set -euo pipefail\n{block}\nrun_contained python3 {script}\n"],
        cwd=tmp_path, input="piped\n", capture_output=True, text=True, check=False, timeout=120,
        start_new_session=True,
    )  # fmt: skip
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    assert "sigint True" in done.stdout
    assert "stdin piped" in done.stdout


@CONTAINED
def test_an_orphan_reparented_to_the_runs_init_is_reaped(tmp_path: Path) -> None:
    """troupe's grandchild test, in small: a Python command (as mutation_run.py is) orphans a
    grandchild and kills it. Unless pid 1 reaps it, it stays a zombie, which troupe counts as
    running (#347)."""
    script = tmp_path / "orphan.py"
    script.write_text(ORPHAN, encoding="utf-8")
    done = run_contained(tmp_path, f"run_contained python3 {script}")
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    assert "reaped" in done.stdout


@CONTAINED
@pytest.mark.parametrize(
    ("command", "status"),
    [("sh -c 'exit 3'", 3), ("sh -c 'kill -9 $$'", 137)],
)
def test_the_commands_status_passes_through_the_init(
    tmp_path: Path, command: str, status: int
) -> None:
    done = run_contained(tmp_path, f"run_contained {command}")
    assert done.returncode == status, (done.returncode, done.stdout, done.stderr)


@CONTAINED
def test_a_status_above_128_is_reported_as_the_signal_it_means(tmp_path: Path) -> None:
    # The command (pid 2, under the init bash) kills a child of its own and passes its 137 on,
    # which the init returns.
    done = run_contained(tmp_path, "run_contained bash -c 'sh -c \"kill -9 \\$\\$\"; exit $?'")
    assert done.returncode == 137, (done.returncode, done.stdout, done.stderr)
    assert "::error::the mutation run was killed by signal 9" in done.stdout


@CONTAINED
def test_a_run_that_kills_its_own_group_fails_the_step_and_spares_its_shell(
    tmp_path: Path,
) -> None:
    """The scheduled step itself, with a stand-in run that kills its own process group. The script
    runs in a fresh session, so even a broken step can't reach this test."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    # A child kills its group, the run's session: the stand-in run dies with it, and the init bash
    # (pid 1, which ignores a SIGKILL from inside its namespace) reports the 137.
    (bin_dir / "uv").write_text("#!/bin/sh\nsh -c 'kill -9 0'\nexit $?\n", encoding="utf-8")
    (bin_dir / "uv").chmod(0o755)
    (tmp_path / "target").mkdir()
    readings = tmp_path / "out" / "resources-troupe.log"
    readings.parent.mkdir()
    readings.write_text("09:00:00 mem_available_mb=1500\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_")} | {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "REPOSITORY": "troupe",
        "PREVIOUS": "",
        "RESOURCES": str(readings),
        "RESOURCES_SECONDS": "30",
    }
    done = subprocess.run(
        ["bash", "-e", "-c", step_script(SCHEDULED, "mutate", "Mutate")],
        cwd=tmp_path / "target", env=env, capture_output=True, text=True, check=False,
        timeout=60, start_new_session=True,
    )  # fmt: skip
    assert done.returncode == 137, (done.returncode, done.stdout, done.stderr)
    # The step's own shell lived to run its exit trap: the readings' summary.
    assert "resources: lowest mem_available_mb=1500 at 09:00:00" in done.stdout


# The verdict is the run's own (#659): on every OS, with a stand-in sudo whose systemd-run fails
# to start, or runs the init bash unprivileged, and whose journalctl prints lines for the recorded
# unit.

FAKE_SUDO = """#!/bin/sh
here=$(dirname "$0")
case "$1" in
  systemd-run)
    for arg; do case "$arg" in --unit=*) echo "${arg#--unit=}" > "$here/unit";; esac; done
    if [ -e "$here/start-error" ]; then cat "$here/start-error" >&2; exit 1; fi
    while [ "$1" != "--" ]; do shift; done
    shift
    exec "$@";;
  journalctl) sed "s/UNIT/$(cat "$here/unit")/g" "$here/journal";;
esac
"""

UUID = "0f1e2d3c-4b5a-4697-8877-665544332211"

OOM_KILL = (
    "Dec 24 09:00:00 runner kernel: oom-kill:constraint=CONSTRAINT_MEMCG,nodemask=(null),cpuset=/,"
    "mems_allowed=0,oom_memcg=/system.slice/{scope},task_memcg=/system.slice/{scope},task=python3,"
    "pid=4321,uid=1001\n"
)


def run_with_stand_in_sudo(
    tmp_path: Path, command: str, journal: str = "", start_error: str | None = None
) -> tuple[subprocess.CompletedProcess[str], str]:
    """The block with the stand-in sudo, as job `check` of run 659; also the unit it asked for."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "sudo").write_text(FAKE_SUDO, encoding="utf-8")
    (bin_dir / "sudo").chmod(0o755)
    (bin_dir / "journal").write_text(journal, encoding="utf-8")
    if start_error is not None:
        (bin_dir / "start-error").write_text(start_error, encoding="utf-8")
    (tmp_path / "uuid").write_text(UUID + "\n", encoding="utf-8")
    done = run_contained(
        tmp_path, f"run_contained {command}",
        PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", GITHUB_RUN_ID="659",
        GITHUB_JOB="check", MUTATION_UUID_SOURCE=str(tmp_path / "uuid"),
    )  # fmt: skip
    unit = bin_dir / "unit"
    return done, unit.read_text(encoding="utf-8").strip() if unit.exists() else ""


def test_the_unit_is_named_for_the_run_the_job_and_a_uuid(tmp_path: Path) -> None:
    done, unit = run_with_stand_in_sudo(tmp_path, "sh -c 'echo inside'")
    assert done.returncode == 0, (done.stdout, done.stderr)
    assert "inside" in done.stdout
    assert unit == f"mutation-659-check-{UUID}"


def test_a_run_that_never_started_says_so_with_systemd_runs_error_not_out_of_memory(
    tmp_path: Path,
) -> None:
    """#659 itself: the scope's name was taken, and the kernel's log held out-of-memory lines for
    that very name, from the run that had it first."""
    error = (
        f"Failed to start transient scope unit: Unit mutation-659-check-{UUID}.scope was already "
        "loaded or has a fragment file.\n"
    )
    done, _ = run_with_stand_in_sudo(
        tmp_path, "sh -c 'echo inside'", OOM_KILL.format(scope="UNIT.scope"), error
    )
    assert done.returncode == 1, (done.stdout, done.stderr)
    assert f"::error::the mutation run never started: {error.strip()}\n" in done.stdout
    assert "inside" not in done.stdout
    assert "out of memory" not in done.stdout
    assert error.strip() in done.stderr, "systemd-run's error no longer reaches the log"


def test_a_start_failure_that_prints_nothing_still_says_it_never_started(tmp_path: Path) -> None:
    done, _ = run_with_stand_in_sudo(tmp_path, "true", OOM_KILL.format(scope="UNIT.scope"), "")
    assert done.returncode == 1, (done.stdout, done.stderr)
    assert "::error::the mutation run never started: nothing was printed to say why" in done.stdout


@pytest.mark.parametrize(
    ("journal", "verdict"),
    [
        (OOM_KILL.format(scope="UNIT.scope"), "ran out of memory (MemoryMax 12G)"),
        # Another run's scope whose name begins with this one's: a prefix matched before (#659).
        (OOM_KILL.format(scope="UNIT9.scope"), "exited with status 3"),
        (OOM_KILL.format(scope="other-UNIT.scope"), "exited with status 3"),
        ("Dec 24 runner kernel: Memory cgroup stats for /system.slice/UNIT.scope:\n",
         "exited with status 3"),
        ("", "exited with status 3"),
    ],
)  # fmt: skip
def test_a_started_run_is_judged_out_of_memory_by_its_own_scopes_lines_only(
    tmp_path: Path, journal: str, verdict: str
) -> None:
    done, _ = run_with_stand_in_sudo(tmp_path, "sh -c 'exit 3'", journal)
    assert done.returncode == 3, (done.stdout, done.stderr)
    assert [line for line in done.stdout.splitlines() if line.startswith("::error::")] == [
        f"::error::the mutation run {verdict}"
    ]


@pytest.mark.parametrize(
    ("scope", "matches"),
    [
        ("mutation-1-check-6129.scope", True),
        ("mutation-1-check-612.scope", False),
        ("mutation-1-check-6129", False),
        # A name's characters are compared, never read as a pattern.
        ("mutation-1-check-61.9.scope", False),
    ],
)
def test_the_out_of_memory_check_compares_the_scopes_whole_name(
    tmp_path: Path, scope: str, matches: bool
) -> None:
    journal = tmp_path / "journal"
    journal.write_text(OOM_KILL.format(scope="mutation-1-check-6129.scope"), encoding="utf-8")
    done = run_contained(tmp_path, f"scope_ran_out_of_memory '{scope}' < '{journal}'")
    assert (done.returncode == 0) is matches, (done.returncode, done.stderr)


@CONTAINED
def test_two_runs_in_one_job_after_one_ran_out_of_memory_both_start_in_scopes_of_their_own(
    tmp_path: Path,
) -> None:
    """#659: the out-of-memory test's scope stayed loaded, failed, and the next test that drew
    its name couldn't start. Here every run is the same run id and job, as on CI."""
    done = run_contained(
        tmp_path,
        "run_contained python3 -c 'b = bytearray(512 * 1024 * 1024)' || true\n"
        "run_contained cat /proc/self/cgroup\n"
        "run_contained cat /proc/self/cgroup\n",
        MUTATION_MEMORY_MAX="64M", GITHUB_RUN_ID="659", GITHUB_JOB="check",
    )  # fmt: skip
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    assert "::error::the mutation run ran out of memory (MemoryMax 64M)" in done.stdout
    assert "never started" not in done.stdout
    scopes = [
        line.rsplit("/", 1)[1] for line in done.stdout.splitlines() if line.startswith("0::")
    ]  # fmt: skip
    assert len(scopes) == 2, done.stdout
    assert len(set(scopes)) == 2, scopes
    for scope in scopes:
        assert re.fullmatch(r"mutation-659-check-[0-9a-f-]{36}\.scope", scope), scope
