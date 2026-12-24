"""A re-run reads only what the earlier attempts left (spec: pr-review-reading, "A re-run reads only
what the earlier attempts left", "Carried reads are accepted only for the same commit and file
list"; review-keeps-reading design D4, owner 2026-12-24, #633).

Each gathering job saves what the review has read so far in the actions cache, keyed by the run, the
attempt and the job. A re-run's plan restores the newest entry and accepts it only for this run's
merge commit and list of changed files, and only for lines that list holds."""

import copy
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import REPO, clean_env
from test_claude_review_workflow import (
    ACTION,
    ADDED,
    CHECKOUT,
    MODIFIED,
    Session,
    gather_step,
    lines_of,
    merged,
    plan_step,
    problems,
    review,
    run_step,
)

SHA = "a" * 40
CACHE_SHA = "55cc8345863c7cc4c66a329aec7e433d2d1c52a9"
RESTORE = {
    "path": "${{ runner.temp }}/carry",
    "key": "claude-review-read-${{ github.run_id }}-${{ github.run_attempt }}-plan",
    "restore-keys": "claude-review-read-${{ github.run_id }}-",
}
SAVE = {
    "path": "${{ runner.temp }}/carry",
    "key": "claude-review-read-${{ github.run_id }}-${{ github.run_attempt }}-${{ github.job }}",
}


def cache_steps(w: dict[str, Any], kind: str) -> dict[str, list[dict[str, Any]]]:
    return {
        name: [s for s in job.get("steps", []) if str(s.get("uses", "")).startswith(kind)]
        for name, job in w["jobs"].items()
        if any(str(s.get("uses", "")).startswith(kind) for s in job.get("steps", []))
    }


def test_only_the_plan_restores_and_only_on_a_re_run() -> None:
    found = cache_steps(review(), "actions/cache/restore@")
    assert list(found) == ["plan"]
    (step,) = found["plan"]
    assert step["uses"] == f"actions/cache/restore@{CACHE_SHA}"
    assert step["if"] == "github.run_attempt != '1'"
    assert step["with"] == RESTORE


def test_only_the_gathering_jobs_save_with_a_key_of_their_own() -> None:
    found = cache_steps(review(), "actions/cache/save@")
    assert sorted(found) == ["follow-1", "follow-2", "resolve"]
    for steps in found.values():
        (step,) = steps
        assert step == {"uses": f"actions/cache/save@{CACHE_SHA}", "with": SAVE}


def test_the_cache_is_pinned_as_the_mutation_workflow_pins_it() -> None:
    text = (REPO / ".github" / "workflows" / "mutation.yml").read_text(encoding="utf-8")
    assert f"actions/cache/restore@{CACHE_SHA} # v6.1.0" in text


def test_no_job_that_touches_the_cache_runs_claude_and_no_saving_job_checks_out() -> None:
    w = review()
    for kind in ("actions/cache/restore@", "actions/cache/save@"):
        for name in cache_steps(w, kind):
            uses = [str(s.get("uses", "")) for s in w["jobs"][name]["steps"]]
            assert not any(u.startswith(f"{ACTION}@") for u in uses), name
            if kind.endswith("save@"):
                assert not any(u.startswith(f"{CHECKOUT}@") for u in uses), name


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (lambda w: w["jobs"]["follow-1"]["steps"].insert(0, {"uses": f"{CHECKOUT}@x"}), "follow-1"),
        (lambda w: w["jobs"]["plan"]["steps"].pop(3), "plan's steps are"),
        (lambda w: w["jobs"]["resolve"]["steps"].pop(7), "resolve's steps are"),
    ],
)
def test_a_changed_cache_step_is_named(change: Any, said: str) -> None:  # noqa: ANN401
    w = copy.deepcopy(review())
    change(w)
    assert any(said in p for p in problems(w)), problems(w)


def run_plan_with(
    workspace: Path, temp: Path | None, sha: str = SHA
) -> tuple[str, dict[str, Any], Any]:
    """Run the plan step with RUNNER_TEMP and the merge commit set: its log, files.json and
    round-1.json."""
    outputs = workspace.parent / "outputs"
    outputs.write_text("", encoding="utf-8")
    script = workspace.parent / "plan.py"
    script.write_text(str(plan_step(review())["run"]), encoding="utf-8")
    env = {**clean_env(), "GITHUB_OUTPUT": str(outputs), "RUNNER_TEMP": str(temp or ""),
           "GITHUB_SHA": sha}  # fmt: skip
    done = subprocess.run(
        [sys.executable, str(script)], cwd=workspace, capture_output=True, text=True,
        encoding="utf-8", env=env, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stdout + done.stderr
    folder = workspace / ".review-diff"
    files = json.loads((folder / "files.json").read_text(encoding="utf-8"))
    plan = json.loads((folder / "round-1.json").read_text(encoding="utf-8"))
    return done.stdout, files, plan


CODE = {f"src/m{i:02}.py": lines_of(30) for i in range(5)}


def first_attempt(tmp_path: Path) -> tuple[Path, Path, dict[str, Any], Any]:
    workspace = merged(tmp_path, {}, {**CODE, "README.md": b"r\n"})
    temp = tmp_path / "runner-temp"
    temp.mkdir()
    _, files, plan = run_plan_with(workspace, temp)
    return workspace, temp, files, plan


def full(files: dict[str, Any], *paths: str) -> dict[str, list[list[int]]]:
    return {t["path"]: [[1, t["lines"]]] for f in files["files"] if f["path"] in paths
            for t in f["targets"]}  # fmt: skip


def save(temp: Path, saved: object) -> None:
    (temp / "carry").mkdir(exist_ok=True)
    (temp / "carry" / "read.json").write_text(json.dumps(saved), encoding="utf-8")


def test_a_re_run_plans_only_what_earlier_attempts_left_and_the_lead(tmp_path: Path) -> None:
    workspace, temp, files, plan = first_attempt(tmp_path)
    assert sorted(set(plan["assign"].values())) == [1, 2, 3]
    covered = full(files, "src/m00.py", "src/m01.py", "src/m02.py", "README.md")
    save(temp, {"sha": SHA, "listed": files["listed"], "covered": covered})
    log, again, plan = run_plan_with(workspace, temp)
    # 60 Reads left fit one part, so the lead reads them, and the read prose is on no list.
    assert plan["assign"] == {"src/m03.py": 1, "src/m04.py": 1}
    assert len(plan["parts"]) == 1
    assert "read 4 file(s) in full" in log
    assert again["listed"] == files["listed"]
    carried = json.loads((workspace / ".review-diff" / "carried.json").read_text("utf-8"))
    assert carried == {"covered": covered}


def test_a_re_run_with_everything_read_plans_the_lead_alone(tmp_path: Path) -> None:
    workspace, temp, files, _ = first_attempt(tmp_path)
    covered = full(files, *CODE, "README.md")
    save(temp, {"sha": SHA, "listed": files["listed"], "covered": covered})
    _, _, plan = run_plan_with(workspace, temp)
    assert (plan["assign"], len(plan["parts"])) == ({}, 1)


@pytest.mark.parametrize(
    ("saved", "why"),
    [
        (lambda f: {"sha": "b" * 40, "listed": f["listed"], "covered": {}}, "another merge commit"),
        (lambda f: {"sha": SHA, "listed": "0" * 64, "covered": {}}, "another list"),
        (lambda f: {"sha": SHA, "listed": f["listed"], "covered": {"src/x.py": [[1, 2]]}},
         "a path or line"),
        (lambda f: {"sha": SHA, "listed": f["listed"],
                    "covered": {"src/m00.py": [[1, 6001]]}}, "a path or line"),
        (lambda f: {"sha": SHA, "listed": f["listed"],
                    "covered": {"src/m00.py": [[True, 6000]]}}, "a path or line"),
        (lambda f: ["not", "a", "record"], "isn't a record"),
    ],
)  # fmt: skip
def test_an_earlier_attempt_s_reads_that_don_t_match_count_for_nothing(
    tmp_path: Path,
    saved: Callable[[dict[str, Any]], object],
    why: str,
) -> None:
    workspace, temp, files, first = first_attempt(tmp_path)
    save(temp, saved(files))
    log, _, plan = run_plan_with(workspace, temp)
    assert "::notice title=Earlier reads ignored::" in log
    assert why in log
    assert plan["assign"] == first["assign"]
    assert not (workspace / ".review-diff" / "carried.json").exists()


def test_malformed_saved_reads_count_for_nothing(tmp_path: Path) -> None:
    workspace, temp, _, first = first_attempt(tmp_path)
    (temp / "carry").mkdir()
    (temp / "carry" / "read.json").write_text("{", encoding="utf-8")
    log, _, plan = run_plan_with(workspace, temp)
    assert "Earlier reads ignored" in log
    assert plan["assign"] == first["assign"]


def test_reads_planted_in_the_workspace_are_never_restored(tmp_path: Path) -> None:
    """Without RUNNER_TEMP the plan reads no saved reads, never `carry/read.json` in the checkout,
    which the pull request controls."""
    workspace, _, files, first = first_attempt(tmp_path)
    (workspace / "carry").mkdir()
    planted = {"sha": SHA, "listed": files["listed"], "covered": full(files, *CODE, "README.md")}
    (workspace / "carry" / "read.json").write_text(json.dumps(planted), encoding="utf-8")
    _, _, plan = run_plan_with(workspace, None)
    assert plan["assign"] == first["assign"]


def gather(session: Session) -> str:
    outputs = session.tmp_path / "outputs"
    outputs.write_text("", encoding="utf-8")
    env = {"GITHUB_OUTPUT": str(outputs), "GITHUB_SHA": SHA,
           "GITHUB_STEP_SUMMARY": str(session.tmp_path / "summary.md")}  # fmt: skip
    done = run_step(gather_step(review()), session.tmp_path, session.tmp_path, env)
    assert done.returncode == 0, done.stdout + done.stderr
    return outputs.read_text(encoding="utf-8")


def listed_session(tmp_path: Path) -> Session:
    session = Session(tmp_path, [MODIFIED, ADDED])
    text = json.dumps({"listed": "d" * 64, "files": [MODIFIED, ADDED]})
    (session.kept / "files.json").write_text(text, encoding="utf-8")
    return session


def test_the_gathering_keeps_what_was_read_for_a_re_run(tmp_path: Path) -> None:
    session = listed_session(tmp_path)
    session.read("src/a.py", range(1, 31))
    session.read("src/b.py", range(1, 11))
    session.read("src/b.py", range(21, 31))
    session.measure(1, 1)
    gather(session)
    saved = json.loads((tmp_path / "runner-temp" / "carry" / "read.json").read_text("utf-8"))
    assert saved == {
        "sha": SHA,
        "listed": "d" * 64,
        "covered": {"src/a.py": [[1, 30]], "src/b.py": [[1, 10], [21, 30]]},
    }


def test_the_gathering_counts_what_an_earlier_attempt_read(tmp_path: Path) -> None:
    session = listed_session(tmp_path)
    (session.kept / "carried.json").write_text(
        json.dumps({"covered": {"src/b.py": [[1, 2500]]}}), encoding="utf-8"
    )
    session.read("src/a.py", range(1, 31))
    session.read(".review-diff/src/a.py.diff", range(1, 13))
    session.measure(1, 1)
    said = gather(session)
    assert "coverage=complete" in said
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "and what an earlier attempt of this run read" in summary
    saved = json.loads((tmp_path / "runner-temp" / "carry" / "read.json").read_text("utf-8"))
    assert saved["covered"]["src/b.py"] == [[1, 2500]]


def test_the_workflow_parses_with_its_aliases() -> None:
    w = yaml.safe_load((REPO / ".github" / "workflows" / "claude-review.yml").read_text("utf-8"))
    assert str(gather_step(w, "follow-1")["run"]) == str(gather_step(w)["run"])
