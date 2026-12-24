"""Re-queueing a drop that isn't the pull request's fault: no runner (GitHub's `abandoned`
included), a flaky leg, the changed-line diff match and the caps per cause (spec: auto-merge;
requeue-not-at-fault design). Each tape is a real drop as GitHub answered it
(fixtures/auto_merge/*-requeue.json, provenance.json):

- infrastructure#561's group faef6fa: a leg never got a runner, and main had changed a context line
  of the pull request's patch.
- troupe#789's group e80256d: a leg never got a runner, and `check` failed on `abandoned`.
- troupe#771's group 61e3e8b and troupe#786's group 796be16: legs ran and failed, and passed on
  the pull request's own head.

A read a tape doesn't hold fails.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

import auto_merge as am
import auto_merge_requeue as rq

pytestmark = pytest.mark.auto_merge

FIXTURES = Path(__file__).parent / "fixtures" / "auto_merge"
CONFIG = am.read_config(Path(__file__).resolve().parents[2])


class Drop:
    """One recorded drop: its tape and the names a test reads it by."""

    def __init__(self, repo: str, number: int, head: str, group: str, base: str) -> None:
        self.repo, self.number, self.head, self.group, self.base = repo, number, head, group, base
        self.full = f"troupe-run/{repo}"
        recorded: dict[str, Any] = json.loads(
            (FIXTURES / f"{repo}-{number}-requeue.json").read_text(encoding="utf-8")
        )
        self.recorded = recorded

    def key(self, path: str) -> str:
        return f"GET repos/{self.full}/{path}"

    def tape(self) -> dict[str, Any]:
        tape = copy.deepcopy(self.recorded)
        tape[f"WRITE POST repos/{self.full}/issues/{self.number}/comments"] = {"id": 5001}
        return tape

    def make(self, tape: dict[str, Any]) -> tuple[am.PullRequest, am.Replay]:
        replay = am.Replay(tape)
        pr = am.PullRequest(
            replay, self.repo, self.number, CONFIG.repositories[self.repo], lambda _: (0, 0)
        )
        return pr, replay

    def jobs(self, tape: dict[str, Any], run: int) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = tape[
            self.key(f"actions/runs/{run}/attempts/1/jobs?per_page=100")
        ]["jobs"]
        return result

    def job(self, tape: dict[str, Any], run: int, name: str) -> dict[str, Any]:
        return next(job for job in self.jobs(tape, run) if job["name"] == name)

    def head_runs(self, tape: dict[str, Any]) -> list[dict[str, Any]]:
        key = self.key(f"actions/runs?head_sha={self.head}&per_page=100&page=1")
        result: list[dict[str, Any]] = tape[key]["workflow_runs"]
        return result

    def comments(self, tape: dict[str, Any]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = tape[
            self.key(f"issues/{self.number}/comments?per_page=100&page=1")
        ]
        return result

    def timeline(self, tape: dict[str, Any]) -> list[dict[str, Any]]:
        key = (
            f'GRAPHQL {{"last": 100, "name": "{self.repo}", "number": {self.number}, '
            '"owner": "troupe-run"}'
        )
        result: list[dict[str, Any]] = tape[key]["repository"]["pullRequest"]["timelineItems"][
            "nodes"
        ]
        return result


I561 = Drop(
    "infrastructure",
    561,
    "0f462c944ad2a2a3dd3076d4ca103bbb0e665158",
    "faef6fa3363f7d930281965184cd6b7d844ff355",
    "20965c9f860ed878694a7fbc5a93aa33ceb5aa95",
)
T789 = Drop(
    "troupe",
    789,
    "2f0081054383949b2027da33725d23f0890d6cd9",
    "e80256d610c15e0f796dadf025ee31332bde67b3",
    "",
)
T771 = Drop(
    "troupe",
    771,
    "9a076b1c2e2abc7ca88820f55b27ccb80dc0dbab",
    "61e3e8b3f52882f10becef39fdca5b7026b5fb25",
    "",
)
T786 = Drop(
    "troupe",
    786,
    "05013265c97c50642b25609a4cbb0c835f8d33d1",
    "796be1673a992328e962997bb52b9d9895d3574d",
    "",
)
GROUP_771 = 49086999827
HEAD_771 = 49073571766
GROUP_786 = 49190700418
FLAKY_771 = (
    "flaky: `check (windows-latest, Python 3.14, shard 2/2)`, `check (macos-latest, Python 3.15)`, "
    "`check` failed here and passed on the head"
)
FLAKY_786 = (
    "flaky: `check (windows-latest, Python 3.15, shard 2/2)`, "
    "`check (windows-latest, Python 3.15, shard 1/2)`, `check` failed here and passed on the head"
)
LOST_789 = "`check (macos-latest, Python 3.14)` never got a runner"


def app_comment(head: str, rows: Sequence[tuple[str, str, str | None]]) -> dict[str, Any]:
    """The App's re-queue record for ``head``, a row per (group, kind, cause); a cause of None
    is a row written before causes were recorded."""
    lines = []
    for n, (group, kind, cause) in enumerate(rows, 1):
        line = rq.row(n, group, kind, [], kind, cause or rq.NO_RUNNER)
        lines.append(line if cause else line.replace(f" {kind} {rq.NO_RUNNER} -->", f" {kind} -->"))
    return {
        "id": 77,
        "user": {"login": am.APP_LOGIN},
        "body": f"<!-- auto-merge:requeue {head} -->\nearlier\n" + "\n".join(lines),
    }


def body(write: dict[str, object]) -> str:
    sent = write["body"]
    assert isinstance(sent, dict)
    return str(sent["body"])


# --- 2.1 The diff match compares changed lines ----------------------------------------------------


def i561_mismatch(tape: dict[str, Any]) -> str | None:
    pr, _ = I561.make(tape)
    drop = rq.Drop(I561.group, "troupe-run-merge", "2026-12-15T14:22:06Z", False)
    return rq.mismatch(pr, drop, I561.base)


def pr_files(tape: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = tape[I561.key(f"compare/main...{I561.head}")]["files"]
    return result


def test_infrastructure_561s_group_matches_though_main_moved_a_context_line() -> None:
    tape = I561.tape()
    group = tape[I561.key(f"compare/{I561.base}...{I561.group}")]["files"]
    ours, theirs = (
        next(f["patch"] for f in files if f["filename"] == ".github/workflows/mutation-pr.yml")
        for files in (pr_files(tape), group)
    )
    assert "setup-uv@1db35dd" in ours
    assert "setup-uv@36300ba" in theirs
    assert i561_mismatch(tape) is None


def test_a_changed_added_line_doesnt_match() -> None:
    tape = I561.tape()
    entry = pr_files(tape)[0]
    entry["patch"] = entry["patch"].replace(
        "+      - uses: actions/setup-node@8fccf15", "+      - uses: actions/setup-node@0000000"
    )
    assert i561_mismatch(tape) == "its changes differ from the dropped group's"


def test_a_changed_removed_line_doesnt_match() -> None:
    tape = I561.tape()
    entry = pr_files(tape)[0]
    entry["patch"] = entry["patch"].replace(
        "-      - uses: actions/setup-node@949feb2", "-      - uses: actions/setup-node@1111111"
    )
    assert i561_mismatch(tape) == "its changes differ from the dropped group's"


def test_an_added_line_dropped_from_the_patch_doesnt_match() -> None:
    tape = I561.tape()
    entry = pr_files(tape)[0]
    entry["patch"] = "\n".join(
        line for line in entry["patch"].splitlines() if not line.startswith("+")
    )
    assert i561_mismatch(tape) == "its changes differ from the dropped group's"


def test_a_file_without_a_patch_is_matched_by_its_blob() -> None:
    tape = I561.tape()
    entry = pr_files(tape)[0]
    del entry["patch"]
    entry["sha"] = "0" * 40
    assert i561_mismatch(tape) == "its changes differ from the dropped group's"


# --- 3.2 Causes, from the recorded groups -----------------------------------------------------


def test_infrastructure_561s_group_is_a_no_runner_drop() -> None:
    found = rq.judge_group(I561.make(I561.tape())[0], I561.group)
    assert found.not_at_fault
    assert found.cause == rq.NO_RUNNER
    assert found.why() == "`guard tests (macos-latest, Python 3.14)` never got a runner"


def test_troupe_789s_abandoned_group_is_a_no_runner_drop() -> None:
    found = rq.judge_group(T789.make(T789.tape())[0], T789.group)
    assert found.not_at_fault
    assert found.cause == rq.NO_RUNNER
    assert found.why() == LOST_789


def test_troupe_771s_group_is_a_flaky_drop() -> None:
    found = rq.judge_group(T771.make(T771.tape())[0], T771.group)
    assert found.not_at_fault
    assert found.cause == rq.FLAKY
    assert found.why() == FLAKY_771


def test_troupe_786s_group_is_a_flaky_drop() -> None:
    found = rq.judge_group(T786.make(T786.tape())[0], T786.group)
    assert found.not_at_fault
    assert found.cause == rq.FLAKY
    assert found.why() == FLAKY_786


# --- 3.1 What keeps a failed job a real failure -------------------------------------------------


def judged_771(tape: dict[str, Any]) -> rq.Groups:
    return rq.judge_group(T771.make(tape)[0], T771.group)


def test_a_leg_that_failed_on_the_head_too_is_a_real_failure() -> None:
    tape = T771.tape()
    T771.job(tape, HEAD_771, "check (macos-latest, Python 3.15)")["conclusion"] = "failure"
    found = judged_771(tape)
    assert not found.not_at_fault
    assert "`check (macos-latest, Python 3.15)` didn't pass on the head either (`CI`)" in (
        found.other
    )


def test_every_leg_of_the_job_failing_is_a_real_failure() -> None:
    tape = T771.tape()
    for job in T771.jobs(tape, GROUP_771):
        if job["name"].startswith("check ("):
            job["conclusion"] = "failure"
            tape.setdefault(T771.key(f"check-runs/{job['id']}/annotations"), [])
    found = judged_771(tape)
    assert not found.not_at_fault
    assert "every leg of `check` failed (`CI`)" in found.other


def test_a_job_with_no_legs_failing_alone_is_a_real_failure() -> None:
    tape = T771.tape()
    for name in (
        "check (windows-latest, Python 3.14, shard 2/2)",
        "check (macos-latest, Python 3.15)",
    ):
        T771.job(tape, GROUP_771, name)["conclusion"] = "success"
    found = judged_771(tape)
    assert not found.not_at_fault
    assert found.flaky == []
    assert "`check` in `CI`" in found.other


def test_a_leg_cancelled_after_it_started_is_a_real_failure() -> None:
    tape = T771.tape()
    T771.job(tape, GROUP_771, "check (macos-latest, Python 3.15)")["conclusion"] = "cancelled"
    found = judged_771(tape)
    assert not found.not_at_fault
    assert "`check (macos-latest, Python 3.15)` in `CI`" in found.other


def test_a_leg_missing_from_the_heads_run_is_a_real_failure() -> None:
    tape = T771.tape()
    jobs = T771.jobs(tape, HEAD_771)
    jobs[:] = [j for j in jobs if j["name"] != "check (macos-latest, Python 3.15)"]
    tape[T771.key(f"actions/runs/{HEAD_771}/attempts/1/jobs?per_page=100")]["total_count"] -= 1
    found = judged_771(tape)
    assert not found.not_at_fault
    assert "`check (macos-latest, Python 3.15)` didn't pass on the head either (`CI`)" in (
        found.other
    )


def test_a_head_with_no_run_of_the_workflow_is_a_real_failure() -> None:
    tape = T771.tape()
    runs = T771.head_runs(tape)
    runs[:] = [r for r in runs if r["name"] != "CI"]
    found = judged_771(tape)
    assert not found.not_at_fault
    assert f"the head {T771.head[:7]} has no run of this workflow (`CI`)" in found.other


def test_a_heads_run_still_going_is_a_real_failure() -> None:
    tape = T771.tape()
    next(r for r in T771.head_runs(tape) if r["id"] == HEAD_771)["status"] = "in_progress"
    found = judged_771(tape)
    assert not found.not_at_fault
    assert f"the head's run {HEAD_771} hasn't finished (`CI`)" in found.other


def test_the_newest_head_run_is_the_one_judged() -> None:
    """troupe#771's head has two CI runs; the older one failing changes nothing."""
    tape = T771.tape()
    older = next(r for r in T771.head_runs(tape) if r["name"] == "CI" and r["id"] != HEAD_771)
    assert older["run_number"] < 2297
    older["conclusion"] = "failure"
    assert judged_771(tape).cause == rq.FLAKY


def test_head_jobs_that_cant_be_read_are_a_real_failure() -> None:
    tape = T771.tape()
    del tape[T771.key(f"actions/runs/{HEAD_771}/attempts/1/jobs?per_page=100")]
    found = judged_771(tape)
    assert not found.not_at_fault
    assert any(o.startswith("the head's runs couldn't be read: ") for o in found.other)


def test_a_flaky_leg_beside_a_real_failure_isnt_requeued() -> None:
    tape = T771.tape()
    guard = next(
        r
        for r in tape[T771.key(f"actions/runs?head_sha={T771.group}&per_page=100&page=1")][
            "workflow_runs"
        ]
        if r["name"] == "guard"
    )
    guard["conclusion"] = "failure"
    found = judged_771(tape)
    assert found.flaky
    assert not found.not_at_fault


def test_a_flaky_leg_beside_a_failed_dco_check_isnt_requeued() -> None:
    tape = T771.tape()
    checks = tape[T771.key(f"commits/{T771.group}/check-runs?per_page=100&page=1")]["check_runs"]
    next(c for c in checks if c["name"] == "DCO")["conclusion"] = "failure"
    found = judged_771(tape)
    assert not found.not_at_fault
    assert "check `DCO` is failure" in found.other


def test_a_drop_with_no_failure_left_reads_no_head_runs() -> None:
    """A no-runner drop costs no more reads than before: the head's runs aren't in its tape."""
    tape = T789.tape()
    assert not any(f"actions/runs?head_sha={T789.head}" in key for key in tape)
    assert rq.judge_group(T789.make(tape)[0], T789.group).not_at_fault


# --- 4.1 and 4.2 Caps per cause, and the record ----------------------------------------------


def test_troupe_786s_flaky_drop_is_requeued_and_says_why() -> None:
    tape = T786.tape()
    pr, replay = T786.make(tape)
    outcome = rq.requeue(pr, "on")
    assert outcome == rq.Outcome(True, f"re-queued (1 of 2, flaky leg): {FLAKY_786}")
    comment, enqueue = replay.writes
    text = body(comment)
    assert text.startswith(f"<!-- auto-merge:requeue {T786.head} -->\n")
    assert "**Not this pull request's fault: auto-merge re-queues this**" in text
    assert f"<!-- requeue-group {T786.group} requeued flaky -->" in text
    assert f"re-queued (1 of 2); {FLAKY_786}" in text
    assert "at once up to 4 times, then once an hour until a day after the first" in text
    assert "at most 2 times" in text
    assert enqueue["graphql"] == "enqueuePullRequest"
    assert enqueue["variables"] == {"id": pr.data["id"], "head": T786.head}


def test_infrastructure_561s_second_drop_is_requeued_two_of_four() -> None:
    tape = I561.tape()
    I561.comments(tape).append(app_comment(I561.head, [("a" * 40, "requeued", None)]))
    pr, replay = I561.make(tape)
    assert rq.requeue(pr, "on").line == (
        "re-queued (2 of 4, no runner): `guard tests (macos-latest, Python 3.14)` never got a "
        "runner"
    )
    assert f"<!-- requeue-group {I561.group} requeued no-runner -->" in body(replay.writes[0])


def test_troupe_789s_third_and_fourth_drops_are_requeued() -> None:
    """In #789's outage the App stopped at its old cap of 2; now drops 3 and 4 are re-queued."""
    earlier = [("a" * 40, "requeued", None), ("b" * 40, "requeued", None)]
    tape = T789.tape()
    T789.comments(tape).append(app_comment(T789.head, earlier))
    pr, replay = T789.make(tape)
    assert rq.requeue(pr, "on").line == f"re-queued (3 of 4, no runner): {LOST_789}"
    tape = T789.tape()
    T789.comments(tape).append(app_comment(T789.head, [*earlier, ("c" * 40, "requeued", None)]))
    pr, replay = T789.make(tape)
    assert rq.requeue(pr, "on").line == f"re-queued (4 of 4, no runner): {LOST_789}"
    assert f"re-queued (4 of 4); {LOST_789}" in body(replay.writes[0])


def test_a_fifth_no_runner_drop_reaches_the_cap() -> None:
    tape = T789.tape()
    rows = [(c * 40, "requeued", rq.NO_RUNNER) for c in "abcd"]
    T789.comments(tape).append(app_comment(T789.head, rows))
    pr, replay = T789.make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(
        True, f"dropped again ({LOST_789}); the no runner cap of 4 is reached"
    )
    (comment,) = replay.writes
    text = body(comment)
    assert f"<!-- requeue-group {T789.group} cap no-runner -->" in text
    assert "no runner cap of 4 reached: the owner re-queues" in text
    assert (
        "Re-queue it by hand with `gh pr merge 789 -R troupe-run/troupe --auto --rebase`." in text
    )


def test_a_third_flaky_drop_reaches_the_flaky_cap() -> None:
    tape = T786.tape()
    rows = [("a" * 40, "requeued", rq.FLAKY), ("b" * 40, "refused", rq.FLAKY)]
    T786.comments(tape).append(app_comment(T786.head, rows))
    pr, replay = T786.make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(
        True, f"dropped again ({FLAKY_786}); the flaky leg cap of 2 is reached"
    )
    (comment,) = replay.writes
    assert f"<!-- requeue-group {T786.group} cap flaky -->" in body(comment)
    assert "flaky leg cap of 2 reached: the owner re-queues" in body(comment)


def test_a_no_runner_drop_after_the_flaky_cap_is_requeued() -> None:
    tape = T789.tape()
    rows = [("a" * 40, "requeued", rq.FLAKY), ("b" * 40, "requeued", rq.FLAKY)]
    T789.comments(tape).append(app_comment(T789.head, rows))
    assert rq.requeue(T789.make(tape)[0], "on").line == (
        f"re-queued (1 of 4, no runner): {LOST_789}"
    )


def test_a_flaky_drop_after_no_runner_requeues_counts_from_nothing() -> None:
    tape = T786.tape()
    rows = [(c * 40, "requeued", rq.NO_RUNNER) for c in "abc"]
    T786.comments(tape).append(app_comment(T786.head, rows))
    assert rq.requeue(T786.make(tape)[0], "on").line.startswith("re-queued (1 of 2, flaky leg)")


def test_a_group_with_a_flaky_leg_and_a_lost_runner_counts_as_flaky() -> None:
    tape = T771.tape()
    leg = T771.job(tape, GROUP_771, "check (ubuntu-latest, Python 3.14)")
    leg.update(conclusion="cancelled", runner_id=0, steps=[])
    tape[T771.key(f"check-runs/{leg['id']}/annotations")] = [
        {
            "message": "The job was not acquired by Runner of type hosted "
            "even after multiple attempts"
        }
    ]
    found = judged_771(tape)
    assert found.not_at_fault
    assert found.cause == rq.FLAKY
    assert found.why() == (f"{FLAKY_771}; `check (ubuntu-latest, Python 3.14)` never got a runner")


def test_old_rows_count_as_no_runner() -> None:
    """A head the App re-queued twice under the old cap has 2 no-runner re-queues left."""
    tape = T786.tape()
    rows: list[tuple[str, str, str | None]] = [
        ("a" * 40, "requeued", None),
        ("b" * 40, "requeued", None),
    ]
    T786.comments(tape).append(app_comment(T786.head, rows))
    record = rq.read_record(T786.make(tape)[0])
    assert record.counted(rq.NO_RUNNER) == 2
    assert record.counted(rq.FLAKY) == 0


def test_a_row_naming_an_unknown_cause_is_an_error() -> None:
    tape = T786.tape()
    comment = app_comment(T786.head, [("a" * 40, "requeued", rq.FLAKY)])
    comment["body"] = comment["body"].replace(" requeued flaky -->", " requeued typo -->")
    T786.comments(tape).append(comment)
    pr, replay = T786.make(tape)
    with pytest.raises(am.AutoMergeError, match="names the cause 'typo', not one of no-runner"):
        rq.requeue(pr, "on")
    assert replay.writes == []


def test_dry_run_and_refused_rows_count_toward_their_own_cause() -> None:
    tape = T786.tape()
    rows = [("a" * 40, "dry-run", rq.FLAKY), ("b" * 40, "refused", rq.NO_RUNNER)]
    T786.comments(tape).append(app_comment(T786.head, rows))
    record = rq.read_record(T786.make(tape)[0])
    assert record.counted(rq.FLAKY) == 1
    assert record.counted(rq.NO_RUNNER) == 1
    assert rq.requeue(T786.make(tape)[0], "on").line.startswith("re-queued (2 of 2, flaky leg)")


def test_dry_run_names_the_cause() -> None:
    pr, replay = T786.make(T786.tape())
    assert rq.requeue(pr, "dry-run").line == (
        f"dropped ({FLAKY_786}): would have re-queued (dry-run)"
    )
    (comment,) = replay.writes
    assert f"<!-- requeue-group {T786.group} dry-run flaky -->" in body(comment)
    assert f"would have re-queued (1 of 2; {FLAKY_786}); dry-run, so nothing was" in body(comment)


def test_troupe_789s_abandoned_row_says_no_runner_and_names_the_leg() -> None:
    pr, replay = T789.make(T789.tape())
    assert rq.requeue(pr, "on").line == f"re-queued (1 of 4, no runner): {LOST_789}"
    text = body(replay.writes[0])
    assert f"<!-- requeue-group {T789.group} requeued no-runner -->" in text
    assert f"re-queued (1 of 4); {LOST_789}" in text


# --- 4.3 Through act() ------------------------------------------------------------------------


def test_act_requeues_an_app_queued_flaky_drop() -> None:
    """troupe#786: the App had queued it; not "re-queueing it is the owner's"."""
    tape = T786.tape()
    T786.comments(tape).append(
        {
            "id": 9,
            "user": {"login": am.APP_LOGIN},
            "body": f"<!-- auto-merge:queued {T786.head} -->",
        }
    )
    pr, replay = T786.make(tape)
    assert am.act(pr, "on") == f"re-queued (1 of 2, flaky leg): {FLAKY_786}"
    assert [w.get("graphql") for w in replay.writes] == [None, "enqueuePullRequest"]


def test_act_requeues_an_owner_queued_flaky_drop() -> None:
    tape = T786.tape()
    T786.timeline(tape)[-2]["actor"] = {"login": "martin-at-hpsgd"}
    pr, _ = T786.make(tape)
    assert am.act(pr, "on") == f"re-queued (1 of 2, flaky leg): {FLAKY_786}"


def test_a_conflict_drop_isnt_requeued() -> None:
    tape = T786.tape()
    T786.timeline(tape)[-1].update(reason="merge_conflict", beforeCommit=None)
    pr, replay = T786.make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(False, "")
    assert replay.writes == []


def test_a_real_failure_through_act_is_the_owners() -> None:
    """The App queued #786; with its leg failing on the head too, the safe-PR rule says
    re-queueing is the owner's, and the run's line says why it wasn't re-queued."""
    tape = T786.tape()
    head_ci = next(r for r in T786.head_runs(tape) if r["name"] == "CI")["id"]
    T786.job(tape, head_ci, "check (windows-latest, Python 3.15, shard 2/2)")["conclusion"] = (
        "failure"
    )
    T786.comments(tape).append(
        {
            "id": 9,
            "user": {"login": am.APP_LOGIN},
            "body": f"<!-- auto-merge:queued {T786.head} -->",
        }
    )
    pr, replay = T786.make(tape)
    line = am.act(pr, "on")
    assert line.startswith("queued once per head: the App queued 0501326 before")
    assert "didn't pass on the head either" in line
    assert replay.writes == []
