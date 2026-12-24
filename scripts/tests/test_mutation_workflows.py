"""The scheduled mutation run and the pull request report hold no secret where they run code, never
block a merge, and keep their budgets and token in step with their declarations (spec:
mutation-testing, mutation-issue-credentials; lint-mutation design D3, D4, D9)."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO
from test_dependabot_issues_workflow import (
    apps,
    declared_inputs,
    environment_of,
    steps_using,
    token_problems,
)

import mutation_pr as pr
import mutation_settings as ms

pytestmark = [pytest.mark.mutation, pytest.mark.oob, pytest.mark.tofu, pytest.mark.schedules]

SCHEDULED = REPO / ".github" / "workflows" / "mutation.yml"
PR = REPO / ".github" / "workflows" / "mutation-pr.yml"
SETTINGS = ms.load_settings((REPO / "scripts" / "mutation.json").read_text(encoding="utf-8"))
APP = "troupe-run-test-quality"


def load(path: Path) -> dict[Any, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def triggers(workflow: dict[Any, Any]) -> set[str]:
    # PyYAML reads the key `on` as True.
    return set(workflow.get(True) or workflow.get("on") or {})


# The scheduled run


def test_the_scheduled_run_runs_on_its_schedule_and_by_hand_only() -> None:
    workflow = load(SCHEDULED)
    assert triggers(workflow) == {"schedule", "workflow_dispatch"}
    # Nightly: each run resumes from the last one's kept state (#378).
    assert workflow[True]["schedule"] == [{"cron": "23 3 * * *"}]
    assert workflow["permissions"] == {}
    assert workflow["concurrency"] == {"group": "mutation", "cancel-in-progress": False}


def test_the_mutate_job_holds_no_secret_and_has_the_budget() -> None:
    mutate = load(SCHEDULED)["jobs"]["mutate"]
    assert mutate["permissions"] == {"contents": "read", "actions": "read"}
    assert "environment" not in mutate
    assert "secrets." not in json.dumps(mutate)
    timeout, budget = mutate["timeout-minutes"], SETTINGS.budget_minutes
    assert timeout == budget + 30, f"mutate's timeout is {timeout}; budget_minutes is {budget}"
    assert mutate["needs"] == "targets"
    assert mutate["strategy"]["matrix"]["repository"] == (
        "${{ fromJSON(needs.targets.outputs.repositories) }}"
    )


def run_targets(tmp_path: Path, named: str) -> tuple[subprocess.CompletedProcess[str], str]:
    """The targets step, over this repository's scripts/mutation.json."""
    out = tmp_path / "github-output"
    out.touch()
    env = dict(os.environ) | {"NAMED": named, "GITHUB_OUTPUT": str(out)}
    script = step_script(SCHEDULED, "targets", "The repositories the list names")
    done = subprocess.run(
        ["bash", "-c", script], cwd=REPO, env=env, capture_output=True, text=True, check=False
    )
    return done, out.read_text(encoding="utf-8")


def test_the_scheduled_runs_repositories_are_the_lists(tmp_path: Path) -> None:
    """One list names the repositories that get mutation testing (#332): the jobs follow it."""
    done, output = run_targets(tmp_path, "all")
    assert done.returncode == 0, done.stderr
    assert (
        output == f"repositories={json.dumps(list(SETTINGS.repositories), separators=(',', ':'))}\n"
    )


def test_a_dispatch_naming_a_listed_repository_runs(tmp_path: Path) -> None:
    done, output = run_targets(tmp_path, "troupe")
    assert done.returncode == 0, done.stderr
    assert output.startswith("repositories=")


def test_a_dispatch_naming_a_repository_the_list_doesnt_fails_naming_the_list(
    tmp_path: Path,
) -> None:
    done, output = run_targets(tmp_path, "website")
    assert done.returncode == 1
    assert "website isn't in scripts/mutation.json's repositories" in done.stdout
    assert '["troupe"]' in done.stdout
    assert output == ""


def test_the_dispatch_names_its_repository_as_text_not_a_fixed_choice() -> None:
    inputs = load(SCHEDULED)[True]["workflow_dispatch"]["inputs"]
    assert inputs["repository"] == {
        "description": "One repository scripts/mutation.json lists, or all",
        "type": "string",
        "default": "all",
    }


def test_the_issues_job_checks_out_only_this_repository_and_asks_for_the_apps_permissions() -> None:
    issues = load(SCHEDULED)["jobs"]["issues"]
    assert environment_of(issues) == "mutation-issues"
    assert issues["permissions"] == {"contents": "read", "pull-requests": "read"}
    for step in steps_using(issues, "actions/checkout"):
        given = step.get("with") or {}
        assert "repository" not in given, given
        assert "ref" not in given, given
    granted = declared_inputs(apps(), APP)
    assert granted == {"permission-issues": "write"}, f"{APP} is declared with {granted}"
    problems = token_problems(
        issues, "issues", "TEST_QUALITY_APP_PRIVATE_KEY", "TEST_QUALITY_APP_CLIENT_ID", granted
    )
    assert problems == []


def test_the_token_asking_for_more_than_the_app_is_granted_is_named() -> None:
    issues = load(SCHEDULED)["jobs"]["issues"]
    [mint] = steps_using(issues, "create-github-app-token")
    mint["with"]["permission-pull-requests"] = "write"
    problems = token_problems(
        issues,
        "issues",
        "TEST_QUALITY_APP_PRIVATE_KEY",
        "TEST_QUALITY_APP_CLIENT_ID",
        {"permission-issues": "write"},
    )
    assert problems == [
        "issues's token asks for permission-pull-requests: write, which it isn't granted"
    ]


def test_the_board_job_adds_only_issues_in_the_three_repositories() -> None:
    board = load(SCHEDULED)["jobs"]["board"]
    assert environment_of(board) == "board"
    script = board["steps"][-1]["run"]
    assert (
        "^https://github\\.com/troupe-run/(troupe|website|infrastructure)/issues/[0-9]+$" in script
    )


def test_the_scheduled_run_is_watched_for_stopping() -> None:
    watched = json.loads((REPO / "scripts" / "watched-schedules.json").read_text(encoding="utf-8"))
    assert {
        "repository": "infrastructure",
        "workflow": "mutation.yml",
        "max_age_days": 2,
    } in watched


# The kept state (#378, mutation-incremental design D1, D1a)

CACHE = "actions/cache"


def mutate_steps() -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = load(SCHEDULED)["jobs"]["mutate"]["steps"]
    return steps


def scheduled_step(name: str) -> dict[str, Any]:
    [step] = [s for s in mutate_steps() if s.get("name") == name]
    return step


def test_a_dispatch_can_name_one_unit_or_ask_for_a_full_refresh() -> None:
    inputs = load(SCHEDULED)[True]["workflow_dispatch"]["inputs"]
    assert inputs["unit"]["type"] == "string"
    assert inputs["unit"]["default"] == ""
    assert inputs["full-refresh"] == {
        "description": "Discard the kept mutmut state and fill afresh",
        "type": "boolean",
        "default": False,
    }
    mutate = scheduled_step("Mutate")
    assert mutate["env"]["UNIT"] == "${{ inputs.unit }}"
    assert mutate["env"]["MUTATION_FULL_REFRESH"] == "${{ inputs.full-refresh }}"
    assert 'args+=(--unit "$UNIT")' in mutate["run"]


def test_the_state_is_restored_before_mutating_newest_first_by_repository_and_mutmut_version() -> (
    None
):
    steps = mutate_steps()
    names = [s.get("name") for s in steps]
    [key] = [s for s in steps if s.get("name") == "The kept state's cache key"]
    assert 'prefix="mutmut-state-$REPOSITORY-mutmut$mutmut-"' in key["run"]
    assert "key=$prefix$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" in key["run"]
    [restore] = [s for s in steps if s.get("name") == "Restore the kept state"]
    assert restore["uses"].startswith(f"{CACHE}/restore@")
    assert restore["with"] == {
        "path": "state",
        "key": "${{ steps.state.outputs.key }}",
        "restore-keys": "${{ steps.state.outputs.prefix }}",
    }
    assert names.index("Restore the kept state") < names.index("Mutate")
    env = scheduled_step("Mutate")["env"]
    assert env["MUTATION_STATE"] == "${{ github.workspace }}/state"
    assert env["MUTATION_PREVIOUS_STATE"] == (
        "${{ runner.temp }}/previous/state-${{ matrix.repository }}.json"
    )
    assert env["MUTATION_RUN_ID"] == "${{ github.run_id }}"


def test_the_repositorys_baselines_are_kept_before_the_run_whatever_it_exits() -> None:
    """A run that exits 3 for lost state still hands on its report, so the issues job must get
    the baselines too: copied before the run, or a below-baseline issue is closed (#380)."""
    script = scheduled_step("Mutate")["run"]
    assert script.index('cp quality-gates.toml "../out/quality-gates-$REPOSITORY.toml"') < (
        script.index("run_contained uv run --no-config --no-project")
    )


def test_the_save_keeps_only_this_runs_units_over_the_newest_entry_on_any_outcome() -> None:
    """Two runs overlapping, despite the concurrency group, can't drop each other's progress on a
    unit only one ran: the newest entry is restored again just before the save (D1a)."""
    steps = mutate_steps()
    names = [s.get("name") for s in steps]
    after = [
        "Keep what a killed run finished",
        "Set this run's state aside",
        "Restore the newest kept state again",
        "Keep this run's units over the newest kept state",
        "Save the kept state",
        "Check the kept state was saved",
    ]
    assert [n for n in names if n in after] == after
    assert names.index("Mutate") < names.index(after[0])
    by_name = {s.get("name"): s for s in steps}
    for name in after:
        assert by_name[name]["if"].startswith("always() && steps.skip.outputs.skip != 'true'")
    # A run killed outright wrote no record: its finished results are harvested first (#380).
    harvest = by_name["Keep what a killed run finished"]
    assert "hashFiles('out/state-*.json') == ''" in harvest["if"]
    assert "steps.mutate.outcome != 'skipped'" in harvest["if"]
    assert "state-harvest" in harvest["run"]
    # A killed full-refresh dispatch is a fresh fill, which the harvest can only tell from this.
    assert harvest["env"]["MUTATION_FULL_REFRESH"] == "${{ inputs.full-refresh }}"
    for name in after[1:]:
        assert "hashFiles('out/state-*.json') != ''" in by_name[name]["if"]
    again = by_name["Restore the newest kept state again"]
    assert again["uses"].startswith(f"{CACHE}/restore@")
    assert again["with"]["path"] == "state"
    assert again["with"]["restore-keys"] == "${{ steps.state.outputs.prefix }}"
    assert "state-merge" in by_name["Keep this run's units over the newest kept state"]["run"]
    save = by_name["Save the kept state"]
    assert save["uses"].startswith(f"{CACHE}/save@")
    assert save["with"] == {"path": "state", "key": "${{ steps.state.outputs.key }}"}
    assert "gh cache list" in by_name["Check the kept state was saved"]["run"]


# The pull request report


def test_the_pull_request_report_runs_on_pull_requests_only() -> None:
    workflow = load(PR)
    assert triggers(workflow) == {"pull_request"}
    assert workflow[True]["pull_request"] == {
        "types": ["opened", "synchronize", "reopened", "ready_for_review", "labeled"]
    }
    assert workflow["permissions"] == {}


def test_the_job_that_runs_the_pull_requests_code_holds_no_write_token() -> None:
    mutate = load(PR)["jobs"]["mutate"]
    assert mutate["permissions"] == {"contents": "read"}
    assert "environment" not in mutate
    assert "secrets." not in json.dumps(mutate)
    assert mutate["needs"] == "listed"
    assert mutate["if"] == (
        "${{ !github.event.pull_request.draft && needs.listed.outputs.listed == 'true' }}"
    )
    assert mutate["timeout-minutes"] == SETTINGS.pr_budget_minutes + 30


def mutate_step(name: str) -> dict[str, Any]:
    [step] = [s for s in load(PR)["jobs"]["mutate"]["steps"] if s.get("name") == name]
    found: dict[str, Any] = step
    return found


def test_the_mutate_job_tests_the_merge_with_the_base_not_the_branch_alone() -> None:
    """A branch made before a delivery lacks scripts/mutation.json and the scripts; the merge with
    the base has them, as the pull request's merge would (troupe#444's run; #332)."""
    [checkout] = steps_using(load(PR)["jobs"]["mutate"], "actions/checkout")
    assert checkout["with"] == {"ref": "${{ github.sha }}", "fetch-depth": 0}
    mutate = mutate_step("Mutate what changed")
    assert mutate["env"] == {
        "MERGE": "${{ github.sha }}",
        "RESOURCES": "${{ github.workspace }}/out/resources-pr.log",
        "PEAKS": "${{ github.workspace }}/out/peaks-pr.log",
        "MUTATION_SCRIPTS": "${{ github.workspace }}/scripts",
    }
    assert 'BASE=$(git rev-parse "$MERGE^1")' in mutate["run"]
    # The head it measured is the merge's second parent, as checked out (D4), on both tools' runs.
    assert 'PR_HEAD=$(git rev-parse "$MERGE^2")' in mutate["run"]
    passed = re.findall(r'out/pr-report\.json \\\n\s+--pr-head "\$PR_HEAD"\n', mutate["run"])
    assert len(passed) == 2, passed
    assert "pull_request.head.sha" not in json.dumps(load(PR)["jobs"]["mutate"])


def git(cwd: Path, *args: str) -> str:
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}  # fmt: skip
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | identity
    done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_the_merges_first_parent_gives_only_the_pull_requests_lines(tmp_path: Path) -> None:
    """Diffing the merge against its first parent, as the job does, reports only what the pull
    request changed, while the checkout holds what main delivered after the branch was made."""
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "base")
    git(tmp_path, "switch", "-q", "-c", "branch")
    (tmp_path / "a.py").write_text("x = 1\ny = 3\n", encoding="utf-8")
    git(tmp_path, "commit", "-q", "-am", "the pull request")
    git(tmp_path, "switch", "-q", "main")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mutation.json").write_text("{}\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "a delivery after the branch was made")
    git(tmp_path, "merge", "-q", "--no-ff", "-m", "merge", "branch")
    merge = git(tmp_path, "rev-parse", "HEAD")
    base = git(tmp_path, "rev-parse", f"{merge}^1")
    # The merge's second parent is the pull request's head: the one the report names (D4).
    assert git(tmp_path, "rev-parse", f"{merge}^2") == git(tmp_path, "rev-parse", "branch")
    assert pr.changed_lines(pr.git_diff(tmp_path, base, merge)) == {"a.py": {2}}
    assert git(tmp_path, "ls-tree", "--name-only", "-r", merge).splitlines() == [
        "a.py",
        "scripts/mutation.json",
    ]


def run_listed(tmp_path: Path, repository: str) -> tuple[subprocess.CompletedProcess[str], str]:
    """The gate step, over this repository's scripts/mutation.json."""
    out = tmp_path / "github-output"
    out.touch()
    env = dict(os.environ) | {"GITHUB_REPOSITORY": repository, "GITHUB_OUTPUT": str(out)}
    script = str(load(PR)["jobs"]["listed"]["steps"][-1]["run"])
    done = subprocess.run(
        ["bash", "-c", script], cwd=REPO, env=env, capture_output=True, text=True, check=False
    )
    return done, out.read_text(encoding="utf-8")


def test_a_listed_repositorys_pull_request_is_mutated(tmp_path: Path) -> None:
    done, output = run_listed(tmp_path, "troupe-run/troupe")
    assert done.returncode == 0, done.stderr
    assert output == "listed=true\n"


def test_an_unlisted_repositorys_pull_request_runs_nothing_and_says_why(tmp_path: Path) -> None:
    """infrastructure holds the workflow as its source but isn't on the list (#332): its own pull
    requests mutate nothing, rather than fail."""
    done, output = run_listed(tmp_path, "troupe-run/infrastructure")
    assert done.returncode == 0, done.stderr
    assert output == "listed=false\n"
    assert "infrastructure isn't in scripts/mutation.json's repositories" in done.stdout


def test_the_gate_reads_the_list_from_the_merge_only() -> None:
    listed = load(PR)["jobs"]["listed"]
    assert listed["permissions"] == {"contents": "read"}
    [checkout] = steps_using(listed, "actions/checkout")
    assert checkout["with"] == {
        "ref": "${{ github.sha }}",
        "sparse-checkout": "scripts/mutation.json",
        "sparse-checkout-cone-mode": False,
    }


BEGIN, END = "# resources: begin", "# resources: end"


def sampler_block(path: Path, job: str, step: str) -> str:
    script = step_script(path, job, step)
    assert BEGIN in script, f"{path.name}'s {step!r} step doesn't record the runner's resources"
    return script[script.index(BEGIN) : script.index(END) + len(END)]


def test_both_runs_record_the_runners_resources_the_same_way() -> None:
    """Both mutate jobs carry the one sampler, so a lost runner leaves readings either way
    (#337; mutation-resources design D1)."""
    scheduled = sampler_block(SCHEDULED, "mutate", "Mutate")
    pr = sampler_block(PR, "mutate", "Mutate what changed")
    assert scheduled == pr


def test_the_sampler_logs_and_files_a_reading_a_minute_and_reports_the_lowest(
    tmp_path: Path,
) -> None:
    meminfo = tmp_path / "meminfo"
    meminfo.write_text(
        "MemTotal:       16000000 kB\nMemAvailable:    2048000 kB\nSwapFree:        1024000 kB\n",
        encoding="utf-8",
    )
    loadavg = tmp_path / "loadavg"
    loadavg.write_text("3.50 2.00 1.00 1/200 999\n", encoding="utf-8")
    summary = tmp_path / "summary.md"
    readings = tmp_path / "out" / "resources.log"
    # Earlier readings on both sides of the live one (2000): only the true minimum, with its own
    # time, passes, not the first, the last or the largest.
    readings.parent.mkdir()
    earlier = ("09:00:00 mem_available_mb=3000", "09:01:00 mem_available_mb=1500",
               "09:02:00 mem_available_mb=2500")  # fmt: skip
    readings.write_text("\n".join(earlier) + "\n", encoding="utf-8")
    script = "set -euo pipefail\n" + sampler_block(SCHEDULED, "mutate", "Mutate") + "\nsleep 2.5\n"
    env = dict(os.environ) | {
        "RESOURCES": str(readings),
        "RESOURCES_MEMINFO": str(meminfo),
        "RESOURCES_LOADAVG": str(loadavg),
        "RESOURCES_SECONDS": "1",
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    done = subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True,
        check=False, timeout=30,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    lines = readings.read_text(encoding="utf-8").splitlines()[3:]
    assert len(lines) >= 2
    fields = dict(field.split("=", 1) for field in lines[0].split()[1:])
    assert fields["mem_available_mb"] == "2000"
    assert fields["swap_free_mb"] == "1000"
    assert fields["load1"] == "3.50"
    assert int(fields["disk_free_mb"]) > 0
    assert fields["mutmut_processes"].isdigit()
    logged = [line for line in done.stdout.splitlines() if line.startswith("resources: ")]
    assert len(logged) >= len(lines)
    assert "resources: lowest mem_available_mb=1500 at 09:01:00" in done.stdout
    assert "lowest free memory: 1500 MB at 09:01:00 UTC" in summary.read_text(encoding="utf-8")


def test_the_scheduled_run_keeps_its_readings_with_its_report_whatever_the_outcome() -> None:
    """The readings file is inside out/, which the report upload carries on any outcome but
    cancelled (#337)."""
    steps = load(SCHEDULED)["jobs"]["mutate"]["steps"]
    [mutate] = [s for s in steps if s.get("name") == "Mutate"]
    assert mutate["env"]["RESOURCES"] == (
        "${{ github.workspace }}/out/resources-${{ matrix.repository }}.log"
    )
    [upload] = [
        s for s in steps
        if s.get("with", {}).get("name") == "report-${{ matrix.repository }}"
    ]  # fmt: skip
    assert upload["if"] == "${{ !cancelled() }}"
    assert upload["with"]["path"] == "out/"


JOURNAL = """\
2026-11-19T23:20:00+00:00 runner sshd[5]: Accepted publickey for runner
2026-11-19T23:26:23+00:00 runner kernel: Out of memory: Killed process 123 (python)
2026-11-19T23:26:23+00:00 runner systemd-oomd[1]: Killed /system.slice/x.scope: memory pressure
2026-11-19T23:26:24+00:00 runner systemd[1]: Stopping actions.runner.service...
2026-11-19T23:26:25+00:00 runner CRON[9]: (root) CMD (true)
2026-11-19T23:21:00+00:00 runner systemd[1]: Stopped apt-daily.timer.
2026-11-19T23:21:01+00:00 runner systemd[1]: run-docker-runtime.mount: Deactivated successfully.
2026-11-19T23:21:02+00:00 runner kernel: no room left in the ring buffer
2026-11-19T23:26:26+00:00 runner systemd[1]: mutation-1-m-2.scope: Killing process 4 (SIGKILL).
"""


def run_sampler_exit(
    tmp_path: Path,
    journal: str | None,
    readings_name: str = "resources-troupe.log",
    extra_env: dict[str, str] | None = None,
) -> tuple[str, Path]:
    """The sampler block, exiting at once, with a stand-in sudo that prints `journal` for
    journalctl (or fails, as sudo -n does where it can't run)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fixture = tmp_path / "journal.txt"
    fixture.write_text(journal or "", encoding="utf-8")
    body = f'case "$*" in *journalctl*) cat "{fixture}";; esac\n' if journal else "exit 1\n"
    (bin_dir / "sudo").write_text("#!/bin/sh\n" + body, encoding="utf-8")
    (bin_dir / "sudo").chmod(0o755)
    readings = tmp_path / "out" / readings_name
    script = "set -euo pipefail\n" + sampler_block(SCHEDULED, "mutate", "Mutate") + "\nexit 0\n"
    env = (
        dict(os.environ)
        | {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "RESOURCES": str(readings),
            "RESOURCES_MEMINFO": str(tmp_path / "meminfo"),
            "RESOURCES_LOADAVG": str(tmp_path / "loadavg"),
            "RESOURCES_SECONDS": "30",
        }
        | (extra_env or {})
    )
    (tmp_path / "meminfo").write_text("MemAvailable: 1024 kB\nSwapFree: 0 kB\n", encoding="utf-8")
    (tmp_path / "loadavg").write_text("0.10 0 0 1/1 1\n", encoding="utf-8")
    done = subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True,
        check=False, timeout=30,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    return done.stdout, tmp_path / "out" / "journal-troupe.log"


def test_the_step_saves_the_journal_lines_that_say_who_ended_the_run(tmp_path: Path) -> None:
    """A SIGTERM to the step itself (dry run 44633465646) left no trace of its sender: the exit
    trap now keeps the lines since the step began from the sources that can name one (the kernel's
    OOM lines, systemd-oomd, and systemd on the runner's service or the run's own scope), and not
    other units stopping or words that merely contain "oom" (#361)."""
    stdout, journal = run_sampler_exit(tmp_path, JOURNAL)
    kept = journal.read_text(encoding="utf-8").splitlines()
    assert kept == [
        "2026-11-19T23:26:23+00:00 runner kernel: Out of memory: Killed process 123 (python)",
        "2026-11-19T23:26:23+00:00 runner systemd-oomd[1]: "
        "Killed /system.slice/x.scope: memory pressure",
        "2026-11-19T23:26:24+00:00 runner systemd[1]: Stopping actions.runner.service...",
        "2026-11-19T23:26:26+00:00 runner systemd[1]: mutation-1-m-2.scope: "
        "Killing process 4 (SIGKILL).",
    ]
    assert [line for line in stdout.splitlines() if line.startswith("journal: ")] == [
        f"journal: {line}" for line in kept
    ]


@pytest.mark.parametrize("readings_name", ["readings.log", "resources.log"])
def test_the_journal_file_is_never_the_readings_file(tmp_path: Path, readings_name: str) -> None:
    """A readings file not named resources-<repository>.log once became the journal's own path, so
    the capture overwrote the readings and then deleted them (#361's review)."""
    readings = tmp_path / "out" / readings_name
    readings.parent.mkdir()
    reading = "23:06:49 mem_available_mb=14708 swap_free_mb=3071 disk_free_mb=88678 load1=0.37\n"
    readings.write_text(reading, encoding="utf-8")
    run_sampler_exit(tmp_path, JOURNAL, readings_name)
    assert readings.read_text(encoding="utf-8").startswith(reading), "the readings were lost"
    journals = sorted(p.name for p in (tmp_path / "out").glob("journal-*"))
    assert len(journals) == 1, journals
    assert journals[0] != readings_name
    assert "Out of memory" in (tmp_path / "out" / journals[0]).read_text(encoding="utf-8")


def test_without_a_readable_journal_the_step_saves_nothing_and_still_ends_cleanly(
    tmp_path: Path,
) -> None:
    stdout, journal = run_sampler_exit(tmp_path, None)
    assert not journal.exists()
    assert "journal: " not in stdout


def test_the_pull_request_run_keeps_its_readings_when_it_fails() -> None:
    [upload] = [
        s for s in load(PR)["jobs"]["mutate"]["steps"]
        if s.get("with", {}).get("name") == "resources"
    ]  # fmt: skip
    assert upload["if"] == "${{ !cancelled() }}"
    assert upload["with"]["path"].split() == [
        "out/resources-pr.log",
        "out/journal-pr.log",
        "out/peaks-pr.log",
    ]


def test_the_comment_job_checks_out_the_base_commit_only() -> None:
    comment = load(PR)["jobs"]["comment"]
    assert comment["permissions"] == {"contents": "read", "pull-requests": "write"}
    [checkout] = steps_using(comment, "actions/checkout")
    assert checkout["with"] == {"ref": "${{ github.event.pull_request.base.sha }}"}


def test_neither_workflow_is_a_required_check() -> None:
    required = json.loads((REPO / "tofu" / "required-checks.json").read_text(encoding="utf-8"))
    contexts = {check["context"] for checks in required.values() for check in checks}
    names = {
        job.get("name", key) for path in (SCHEDULED, PR) for key, job in load(path)["jobs"].items()
    }
    assert not contexts & names, contexts & names


def test_the_pull_request_report_and_what_it_runs_are_delivered() -> None:
    import tofu_text

    delivered = set(
        tofu_text.mutation_report_files(
            (REPO / "tofu" / "guard_delivery.tf").read_text(encoding="utf-8")
        )
    )
    needed = {
        ".github/workflows/mutation-pr.yml",
        "scripts/mutation.json",
        "scripts/mutation_children.py",
        "scripts/mutation_pr.py",
        "scripts/mutation_report.py",
        "scripts/mutation_run.py",
        "scripts/mutation_settings.py",
        # mutation_run.py runs it for the survivors' diffs (#404): without it troupe's report fails.
        "scripts/mutation_show.py",
        # mutation_run.py imports it (#378): without it troupe's copy fails on import.
        "scripts/mutation_state.py",
    }
    assert needed <= delivered, needed - delivered
    # The scheduled run, its issue upkeep and the App's credential stay here.
    assert not {".github/workflows/mutation.yml", "scripts/mutation_issues.py"} & delivered
    # Only to the targets the one list names (#332): the delivery reads it, and nothing else.
    tf = (REPO / "tofu" / "guard_delivery.tf").read_text(encoding="utf-8")
    assert (
        'mutation_listed = toset(keys(jsondecode(file("${path.module}/../scripts/mutation.json"))'
        ".repositories))" in tf
    )
    assert (
        "contains(local.mutation_listed, repository) ? local.mutation_report_files : toset([])"
        in tf
    )


# The steps' own scripts, run with gh faked on the PATH (bash, jq and unzip as on the runner)


def step_script(path: Path, job: str, name: str) -> str:
    [step] = [s for s in load(path)["jobs"][job]["steps"] if s.get("name") == name]
    return str(step["run"])


def fake_gh(tmp_path: Path, script: str) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text("#!/bin/sh\n" + script, encoding="utf-8")
    gh.chmod(0o755)
    # The steps run their scripts with uv on the supported Python (spec: python-pin), so uv's
    # directory is on the PATH, and uv keeps using the real cache and Pythons: HOME here is a
    # scratch directory, where uv would otherwise fetch the supported Python again.
    uv = shutil.which("uv")
    assert uv is not None, "uv isn't on the PATH: these steps run their scripts with it"
    dirs = {
        name: subprocess.run([uv, *args], capture_output=True, text=True, check=True).stdout.strip()
        for name, args in (
            ("UV_CACHE_DIR", ["cache", "dir"]),
            ("UV_PYTHON_INSTALL_DIR", ["python", "dir"]),
        )
    }
    path = f"{bin_dir}:{Path(uv).parent}:/usr/bin:/bin:/opt/homebrew/bin"
    return {"PATH": path, "HOME": str(tmp_path), **dirs}


def test_a_previous_run_that_skipped_the_repository_calls_nothing_new_and_doesnt_fail(
    tmp_path: Path,
) -> None:
    import subprocess
    import zipfile

    with zipfile.ZipFile(tmp_path / "artifact.zip", "w") as archive:
        archive.writestr("skipped-troupe", "")
    env = fake_gh(
        tmp_path,
        'case "$*" in\n'
        '  "run list"*) echo 41;;\n'
        '  *"/runs/41/artifacts"*) echo 7;;\n'
        f'  *"/artifacts/7/zip"*) cat "{tmp_path}/artifact.zip";;\n'
        "esac\n",
    )
    out = tmp_path / "github-output"
    out.touch()
    env |= {
        "GH_TOKEN": "x",
        "REPOSITORY": "troupe",
        "GITHUB_REPOSITORY": "troupe-run/infrastructure",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(out),
    }
    script = step_script(SCHEDULED, "mutate", "The previous run's tested commit")
    done = subprocess.run(
        ["bash", "-c", script], env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert "didn't mutate troupe: nothing is called new" in done.stdout
    assert out.read_text(encoding="utf-8") == ""


def test_every_tflint_and_tofu_install_matches_ci() -> None:
    import check

    ci = load(REPO / ".github" / "workflows" / "ci.yml")
    [ci_tofu] = [
        s
        for s in ci["jobs"]["check"]["steps"]
        if str(s.get("uses", "")).startswith("opentofu/setup-opentofu@")
    ]
    for path, job in ((SCHEDULED, "mutate"), (PR, "mutate")):
        steps = load(path)["jobs"][job]["steps"]
        tflint = [
            s for s in steps if str(s.get("uses", "")).startswith("terraform-linters/setup-tflint@")
        ]
        tofu = [s for s in steps if str(s.get("uses", "")).startswith("opentofu/setup-opentofu@")]
        assert [s["with"]["tflint_version"] for s in tflint] == [check.tflint_version()], path.name
        assert [s["with"]["tofu_version"] for s in tofu] == [ci_tofu["with"]["tofu_version"]], (
            path.name
        )


KILLED_WRITER = """
import os, signal, sys
with open(sys.argv[1], "a") as peaks:
    peaks.write("unit troupe\\nmutmut 2097152 1048576\\nm.a__mutmut_9 5818072 5132328\\n")
os.kill(os.getpid(), signal.SIGKILL)
"""


def test_the_step_prints_the_memory_summary_even_when_the_run_was_killed(tmp_path: Path) -> None:
    """The run's cgroup OOM kill took a summary printed by the run down with it (dry run
    44673717060). The step's exit trap, outside the run, prints it from the uploaded file (#371)."""
    peaks = tmp_path / "out" / "peaks-troupe.log"
    peaks.parent.mkdir()
    killed = subprocess.run([sys.executable, "-c", KILLED_WRITER, str(peaks)], check=False)
    assert killed.returncode == -9
    stdout, _ = run_sampler_exit(
        tmp_path,
        None,
        extra_env={"PEAKS": str(peaks), "MUTATION_SCRIPTS": str(REPO / "scripts")},
    )
    assert [line for line in stdout.splitlines() if line.startswith("memory: ")] == [
        "memory: troupe mutmut VmPeak=2048 MB VmHWM=1024 MB",
        "memory: troupe mutant m.a__mutmut_9 VmPeak=5682 MB VmHWM=5012 MB",
        "memory: troupe 2 processes recorded",
    ]


@pytest.mark.parametrize("peaks", [None, ""])
def test_without_peaks_the_step_prints_no_summary_and_ends_cleanly(
    tmp_path: Path, peaks: str | None
) -> None:
    extra = {"MUTATION_SCRIPTS": str(REPO / "scripts")}
    if peaks is not None:
        (tmp_path / "out").mkdir()
        (tmp_path / "out" / "peaks-troupe.log").write_text(peaks, encoding="utf-8")
        extra["PEAKS"] = str(tmp_path / "out" / "peaks-troupe.log")
    stdout, _ = run_sampler_exit(tmp_path, None, extra_env=extra)
    assert "memory: " not in stdout


def test_both_runs_name_their_peaks_file_and_scripts_and_keep_the_file() -> None:
    [scheduled] = [
        s for s in load(SCHEDULED)["jobs"]["mutate"]["steps"] if s.get("name") == "Mutate"
    ]
    assert (
        scheduled["env"]["PEAKS"]
        == "${{ github.workspace }}/out/peaks-${{ matrix.repository }}.log"
    )
    assert scheduled["env"]["MUTATION_SCRIPTS"] == "${{ github.workspace }}/infra/scripts"
    [upload] = [
        s for s in load(PR)["jobs"]["mutate"]["steps"]
        if s.get("with", {}).get("name") == "resources"
    ]  # fmt: skip
    assert "out/peaks-pr.log" in upload["with"]["path"].split()
