"""A job that never got a runner is told from one that ran and failed, its run is re-run at once
up to the third attempt and then names the hourly re-runs, a merge-queue drop is reported on its
pull request, and an aggregate names it as capacity (spec: runner-capacity;
rerun-never-started-jobs design D1-D6, pace-capacity-retries design D4, D5).

GitHub's answers are real payloads recorded in fixtures/runner-capacity (its README says how),
served by a fake `gh` that records every call. A test that needs another value changes that one
field."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import runner_capacity
from runner_capacity import Job, classify, decide, queued_pull_request

FIXTURES = Path(__file__).parent / "fixtures" / "runner-capacity"

INFRA_QUEUE_RUN = 46762302993  # infra#453's queue run: one macOS leg never got a runner
TROUPE_QUEUE_RUN = 46865431013  # troupe#608's queue run: the same
SUPERSEDED_RUN = 44533777339  # a pull request run cancelled by a newer push
UNEXPANDED_RUN = 45962557872  # a push to main cancelled before its matrix expanded

# A moment within a day of every recorded run's creation, and one past it.
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)

LEGS_LINE = (
    "guard tests (macos-latest, Python 3.13): no runner (GitHub capacity), not a test failure; "
    "re-run automatically as attempt 2 of 3 if nothing else failed"
)


def load(name: str) -> Any:  # noqa: ANN401 (JSON)
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def repo_of(run_id: int) -> str:
    return "infrastructure" if run_id in (INFRA_QUEUE_RUN, SUPERSEDED_RUN) else "troupe"


class FakeGh:
    """Serves the recorded run, jobs and annotations; any field can be overridden. Records every
    call, and fails a path listed in `failing`."""

    def __init__(self, run_id: int, **run_fields: Any) -> None:  # noqa: ANN401 (JSON)
        self.repo = repo_of(run_id)
        self.run_id = run_id
        self.run = {**load(f"{self.repo}-{run_id}-run.json"), **run_fields}
        self.jobs = load(f"{self.repo}-{run_id}-jobs.json")
        self.annotations: dict[int, Any] = {}
        self.newer: list[int] = [self.run["run_number"]]
        self.failing: set[str] = set()
        self.failing_exactly: set[str] = set()  # whole paths, after the repository
        self.calls: list[list[str]] = []

    def annotate(self, job_name: str, messages: list[str]) -> None:
        job = next(job for job in self.jobs["jobs"] if job["name"] == job_name)
        self.annotations[job["id"]] = [
            {"annotation_level": "failure", "message": m} for m in messages
        ]

    def __call__(self, args: list[str]) -> str:
        self.calls.append(args)
        path = args[-1] if args[0] == "api" else ""
        exact = path.removeprefix(f"repos/troupe-run/{self.repo}/") in self.failing_exactly
        if exact or any(part in path for part in self.failing):
            raise runner_capacity.ReadError(f"HTTP 500 for {path}")
        if args[0] != "api" or "-X" in args:
            return ""
        return json.dumps(self.read(path))

    def read(self, path: str) -> Any:  # noqa: ANN401 (JSON)
        prefix = f"repos/troupe-run/{self.repo}/"
        assert path.startswith(prefix), path
        rest = path.removeprefix(prefix)
        if rest == f"actions/runs/{self.run_id}":
            return self.run
        if re.fullmatch(rf"actions/runs/{self.run_id}/attempts/\d+/jobs\?per_page=100", rest):
            return self.jobs
        if match := re.fullmatch(r"check-runs/(\d+)/annotations", rest):
            job_id = int(match.group(1))
            if job_id in self.annotations:
                return self.annotations[job_id]
            return load(f"{self.repo}-annotations-{job_id}.json")
        if re.fullmatch(r"actions/workflows/\d+/runs\?.*", rest):
            return {"workflow_runs": [{"run_number": number} for number in self.newer]}
        raise AssertionError(f"unexpected read: {path}")

    @property
    def writes(self) -> list[list[str]]:
        return [call for call in self.calls if call[0] != "api" or "-X" in call]


def jobs_and_annotations(fake: FakeGh) -> tuple[list[Job], dict[int, list[str] | None]]:
    jobs = [Job.from_api(raw) for raw in fake.jobs["jobs"]]
    repository = f"troupe-run/{fake.repo}"
    return jobs, runner_capacity.read_annotations(fake, repository, jobs)


def classified(fake: FakeGh) -> runner_capacity.Classification:
    return classify(*jobs_and_annotations(fake))


def run_of(fake: FakeGh) -> runner_capacity.Run:
    return runner_capacity.Run.from_api(fake.run)


# --- What counts as never-started (D1) --------------------------------------------------------


def test_a_macos_leg_github_couldnt_get_a_runner_for_counts_as_never_started() -> None:
    found = classified(FakeGh(INFRA_QUEUE_RUN))
    assert [job.name for job in found.never_started] == ["guard tests (macos-latest, Python 3.13)"]


def test_a_job_cancelled_by_a_newer_push_doesnt_count_though_it_has_no_runner_or_steps() -> None:
    found = classified(FakeGh(SUPERSEDED_RUN))
    assert found.never_started == []
    runnerless = [job.name for job in found.other if job.runner_id == 0]
    assert "guard tests (macos-latest, Python 3.12)" in runnerless


def test_a_run_cancelled_before_its_matrix_expanded_has_no_never_started_job() -> None:
    found = classified(FakeGh(UNEXPANDED_RUN))
    assert found.never_started == []
    assert "check (${{ matrix.os }}, Python ${{ matrix.python }})" in [j.name for j in found.other]


def test_a_job_whose_annotations_cant_be_read_doesnt_count_and_is_named_unreadable() -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.failing.add("check-runs/143053795588/")
    found = classified(fake)
    assert found.never_started == []
    assert [job.id for job in found.unreadable] == [143053795588]
    assert found.unreadable[0] in found.other


def test_a_linux_job_that_github_couldnt_get_a_runner_for_counts_as_on_macos() -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    leg = next(job for job in fake.jobs["jobs"] if job["id"] == 143053795588)
    leg["name"] = "guard tests (ubuntu-latest, Python 3.13)"
    leg["labels"] = ["ubuntu-latest"]
    found = classified(fake)
    assert [job.name for job in found.never_started] == ["guard tests (ubuntu-latest, Python 3.13)"]


def test_a_job_that_ran_and_failed_isnt_never_started_even_with_githubs_annotation() -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.annotate("guard tests", ["The job was not acquired by Runner of type hosted"])
    found = classified(fake)
    assert "guard tests" in [job.name for job in found.other]


def test_an_aggregate_today_fails_with_no_capacity_line_so_the_run_isnt_capacity_only() -> None:
    found = classified(FakeGh(INFRA_QUEUE_RUN))
    assert [job.name for job in found.other] == ["guard tests"]
    assert not found.capacity_only


def test_an_aggregate_that_named_the_leg_as_capacity_follows_it() -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.annotate("guard tests", [LEGS_LINE, "Process completed with exit code 1."])
    found = classified(fake)
    assert [job.name for job in found.followers] == ["guard tests"]
    assert found.capacity_only


# --- Re-running a run (D4) --------------------------------------------------------------------


def pull_request_run(**fields: Any) -> FakeGh:  # noqa: ANN401 (JSON)
    """infra#453's run as a pull request's, with `guard tests` having named the leg."""
    fake = FakeGh(
        INFRA_QUEUE_RUN, **{"event": "pull_request", "head_branch": "pin-script-python", **fields}
    )
    fake.annotate("guard tests", [LEGS_LINE, "Process completed with exit code 1."])
    return fake


def test_a_pull_request_run_with_one_never_started_leg_is_re_run_as_attempt_2() -> None:
    fake = pull_request_run()
    assert runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1) == 0
    assert fake.writes == [
        [
            "api",
            "-X",
            "POST",
            f"repos/troupe-run/infrastructure/actions/runs/{INFRA_QUEUE_RUN}/rerun-failed-jobs",
        ]
    ]


def test_the_re_run_summary_says_no_runner_and_the_attempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    runner_capacity.rerun(pull_request_run(), "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert "no runner (GitHub capacity): re-ran 1 job, attempt 2 of 3" in summary.read_text()


def test_a_real_failure_beside_a_never_started_leg_isnt_re_run_and_is_named() -> None:
    fake = pull_request_run()
    leg = next(job for job in fake.jobs["jobs"] if job["name"] == "check")
    leg["conclusion"] = "failure"
    fake.annotate("check", ["Process completed with exit code 1."])  # the recorded aggregates' own
    found = classified(fake)
    decision = decide(run_of(fake), found, 0, "troupe-run/infrastructure", NOW)
    assert decision.action == "none"
    assert "`check` didn't pass for another reason" in decision.why
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert fake.writes == []


def test_the_third_attempt_isnt_re_run_and_gives_the_command_to_do_it_by_hand() -> None:
    fake = pull_request_run(run_attempt=3)
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/infrastructure", NOW)
    assert decision.action == "none"
    assert f"`gh run rerun {INFRA_QUEUE_RUN} -R troupe-run/infrastructure --failed`" in decision.why
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 3)
    assert fake.writes == []


def test_attempt_2_is_still_re_run() -> None:
    fake = pull_request_run(run_attempt=2)
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 2)
    assert len(fake.writes) == 1


def test_attempt_2_is_re_run_as_the_last_immediate_attempt_3_of_3() -> None:
    fake = pull_request_run(run_attempt=2)
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/infrastructure", NOW)
    assert decision.action == "rerun"
    assert "attempt 3 of 3" in decision.why


def test_the_third_attempt_says_the_hourly_re_runs_take_over_until_a_day_after_attempt_1() -> None:
    # The run was created at 2026-12-01 22:41:01, so the hourly re-runs end a day later.
    fake = pull_request_run(run_attempt=3)
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/infrastructure", NOW)
    assert decision.action == "none"
    assert decision.why.endswith(
        "re-run hourly while it's the newest run, until 2026-12-02 22:41 UTC, then by hand with "
        f"`gh run rerun {INFRA_QUEUE_RUN} -R troupe-run/infrastructure --failed`"
    )


def test_a_superseded_run_on_its_third_attempt_is_told_so_and_promised_no_hourly_re_run() -> None:
    fake = pull_request_run(run_attempt=3)
    newer = fake.run["run_number"] + 1
    decision = decide(run_of(fake), classified(fake), newer, "troupe-run/infrastructure", NOW)
    assert decision.action == "none"
    assert "a newer run" in decision.why
    assert "hourly" not in decision.why


def test_past_a_day_after_attempt_1_only_the_hand_re_run_is_named() -> None:
    fake = pull_request_run(run_attempt=5)
    later = datetime(2026, 12, 2, 23, 41, tzinfo=UTC)  # 25 hours after attempt 1
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/infrastructure", later)
    assert decision.action == "none"
    assert "hourly until" not in decision.why
    assert decision.why.endswith(
        "the hourly re-runs have ended: re-run by hand with "
        f"`gh run rerun {INFRA_QUEUE_RUN} -R troupe-run/infrastructure --failed`"
    )


def test_a_run_github_gave_no_creation_time_names_the_hand_re_run_the_safe_side() -> None:
    fake = pull_request_run(run_attempt=3, created_at=None)
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/infrastructure", NOW)
    assert "the hourly re-runs have ended: re-run by hand" in decision.why


@pytest.mark.parametrize("raw", [None, "", "yesterday", "2026-12-01T22:41:01", 1764628861])
def test_a_missing_malformed_or_zoneless_timestamp_reads_as_none(raw: object) -> None:
    assert runner_capacity.timestamp(raw) is None


def test_githubs_utc_timestamp_is_read_as_utc() -> None:
    assert runner_capacity.timestamp("2026-12-01T22:41:01Z") == datetime(
        2026, 12, 1, 22, 41, 1, tzinfo=UTC
    )


def test_a_superseded_run_isnt_re_run() -> None:
    fake = pull_request_run()
    fake.newer = [fake.run["run_number"] + 1, fake.run["run_number"]]
    decision = decide(run_of(fake), classified(fake), fake.run["run_number"] + 1, "r", NOW)
    assert decision.action == "none"
    assert "a newer run" in decision.why
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert fake.writes == []


def test_the_newest_run_is_looked_up_for_the_runs_own_branch_and_event() -> None:
    fake = pull_request_run()
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    lookups = [call[-1] for call in fake.calls if "/actions/workflows/" in call[-1]]
    workflow = fake.run["workflow_id"]
    assert lookups == [
        f"repos/troupe-run/infrastructure/actions/workflows/{workflow}/runs"
        "?branch=pin-script-python&event=pull_request&per_page=20"
    ]


def test_mains_newest_push_run_is_re_run() -> None:
    fake = pull_request_run(event="push", head_branch="main")
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert [call[-1].rsplit("/", 1)[-1] for call in fake.writes] == ["rerun-failed-jobs"]


def test_another_workflow_is_re_run_under_the_same_rule() -> None:
    fake = pull_request_run(name="claude review")
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert len(fake.writes) == 1


def test_a_run_with_no_job_lost_to_capacity_isnt_re_run() -> None:
    fake = FakeGh(SUPERSEDED_RUN, event="pull_request")
    runner_capacity.rerun(fake, "troupe-run/infrastructure", SUPERSEDED_RUN, 1)
    assert fake.writes == []


def test_a_run_already_re_run_by_hand_is_left_alone() -> None:
    fake = pull_request_run(run_attempt=2)
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert fake.writes == []


def test_a_read_that_fails_re_runs_nothing_and_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    fake = pull_request_run()
    fake.failing.add("/jobs?")
    assert runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1) == 0
    assert fake.writes == []
    assert "Couldn't read run" in capsys.readouterr().out


def test_a_re_run_github_refuses_fails_the_job() -> None:
    fake = pull_request_run()
    fake.failing.add("rerun-failed-jobs")
    assert runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1) == 1


# --- The merge queue (D5) ---------------------------------------------------------------------


def queue_run() -> FakeGh:
    fake = FakeGh(TROUPE_QUEUE_RUN)
    fake.annotate(
        "check",
        [
            "check (macos-latest, Python 3.14): no runner (GitHub capacity), not a test failure; "
            "the merge queue drops this entry, and auto-merge re-queues #608; if it says it "
            "didn't, re-queue with gh pr merge 608 -R troupe-run/troupe --auto --rebase",
            "Process completed with exit code 1.",
        ],
    )
    return fake


def test_a_queue_run_that_lost_a_leg_isnt_re_run_and_its_pull_request_is_told() -> None:
    fake = queue_run()
    assert runner_capacity.rerun(fake, "troupe-run/troupe", TROUPE_QUEUE_RUN, 1) == 0
    assert len(fake.writes) == 1
    command = fake.writes[0]
    assert command[:5] == ["pr", "comment", "608", "-R", "troupe-run/troupe"]
    body = command[-1]
    assert "dropped from the merge queue for runner capacity, not a test failure" in body.lower()
    assert "Auto-merge re-queues it automatically, the same head up to its limit" in body
    assert (
        "If it says it didn't, re-queue with `gh pr merge 608 -R troupe-run/troupe --auto --rebase`"
        in body
    )
    assert f"https://github.com/troupe-run/troupe/actions/runs/{TROUPE_QUEUE_RUN}" in body


def test_a_queue_run_with_a_real_failure_posts_nothing() -> None:
    fake = FakeGh(TROUPE_QUEUE_RUN)  # `check` failed with no capacity line: a reason of its own
    runner_capacity.rerun(fake, "troupe-run/troupe", TROUPE_QUEUE_RUN, 1)
    assert fake.writes == []


def test_a_queue_branch_that_names_no_pull_request_posts_nothing_and_says_why() -> None:
    fake = queue_run()
    fake.run["head_branch"] = "gh-readonly-queue/main/odd"
    decision = decide(run_of(fake), classified(fake), 0, "troupe-run/troupe", NOW)
    assert decision.action == "none"
    assert "names no pull request" in decision.why


@pytest.mark.parametrize(
    ("branch", "number"),
    [
        ("gh-readonly-queue/main/pr-608-5182972f32d87b777b76e53887aec0163c790bab", 608),
        ("gh-readonly-queue/release/v1/pr-12-abc123", 12),
        ("pin-script-python", None),
        ("gh-readonly-queue/main/pr-x-abc", None),
    ],
)
def test_the_queued_pull_request_is_read_from_the_queue_branch(
    branch: str, number: int | None
) -> None:
    assert queued_pull_request(branch) == number


# --- An aggregate's message (D6) --------------------------------------------------------------


def legs_output(fake: FakeGh, capsys: pytest.CaptureFixture[str], **overrides: Any) -> str:  # noqa: ANN401
    args = {
        "repository": f"troupe-run/{fake.repo}",
        "run_id": fake.run_id,
        "attempt": 1,
        "event": "pull_request",
        "head_branch": "pin-script-python",
        **overrides,
    }
    assert runner_capacity.legs(fake, **args) == 0
    return capsys.readouterr().out


def test_legs_names_a_never_started_leg_and_its_automatic_re_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = legs_output(FakeGh(INFRA_QUEUE_RUN), capsys)
    assert out == f"::error::{LEGS_LINE}\n"


def test_legs_at_the_third_attempt_names_the_hourly_re_runs_and_then_the_hand_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = legs_output(FakeGh(INFRA_QUEUE_RUN), capsys, attempt=3, now=NOW)
    assert out.endswith(
        "; re-run hourly while it's the newest run, until 2026-12-02 22:41 UTC, then by hand with "
        f"gh run rerun {INFRA_QUEUE_RUN} -R troupe-run/infrastructure --failed\n"
    )


def test_legs_past_a_day_after_attempt_1_gives_only_the_hand_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    later = datetime(2026, 12, 2, 23, 41, tzinfo=UTC)
    out = legs_output(FakeGh(INFRA_QUEUE_RUN), capsys, attempt=4, now=later)
    assert out.endswith(
        "; the hourly re-runs have ended: re-run by hand with "
        f"gh run rerun {INFRA_QUEUE_RUN} -R troupe-run/infrastructure --failed\n"
    )


def test_legs_reads_the_run_only_past_the_immediate_attempts(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    legs_output(fake, capsys, now=NOW)
    assert [f"repos/troupe-run/infrastructure/actions/runs/{INFRA_QUEUE_RUN}"] not in [
        call[1:] for call in fake.calls
    ]


def test_legs_that_cant_read_the_run_warns_names_the_hand_re_run_and_exits_0(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.failing_exactly.add(f"actions/runs/{INFRA_QUEUE_RUN}")
    out = legs_output(fake, capsys, attempt=3, now=NOW)
    assert f"::warning::runner capacity: couldn't read when run {INFRA_QUEUE_RUN} began" in out
    assert "the hourly re-runs have ended: re-run by hand with gh run rerun" in out


def test_legs_in_the_merge_queue_says_to_re_queue(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh(TROUPE_QUEUE_RUN)
    out = legs_output(fake, capsys, event="merge_group", head_branch=fake.run["head_branch"])
    assert out.startswith("::error::check (macos-latest, Python 3.14): no runner (GitHub capacity)")
    assert (
        "the merge queue drops this entry, and auto-merge re-queues #608; if it says it didn't, "
        "re-queue with gh pr merge 608 -R troupe-run/troupe --auto --rebase"
    ) in out


def test_leg_line_words_a_pull_requests_lost_leg_and_its_re_run() -> None:
    leg = runner_capacity.Leg("troupe-run/troupe", TROUPE_QUEUE_RUN, 1, "pull_request", "a-change")
    line = runner_capacity.leg_line(
        "check (macos-latest, Python 3.14)", runner_capacity.next_step(leg, NOW)
    )
    assert line == (
        "::error::check (macos-latest, Python 3.14): no runner (GitHub capacity), not a test "
        "failure; re-run automatically as attempt 2 of 3 if nothing else failed"
    )


def test_leg_line_words_a_merge_groups_lost_leg_and_its_re_queue() -> None:
    branch = "gh-readonly-queue/main/pr-608-5182972f32d87b777b76e53887aec0163c790bab"
    leg = runner_capacity.Leg("troupe-run/troupe", TROUPE_QUEUE_RUN, 1, "merge_group", branch)
    line = runner_capacity.leg_line(
        "check (macos-latest, Python 3.14)", runner_capacity.next_step(leg, NOW)
    )
    assert line == (
        "::error::check (macos-latest, Python 3.14): no runner (GitHub capacity), not a test "
        "failure; the merge queue drops this entry, and auto-merge re-queues #608; if it says it "
        "didn't, re-queue with gh pr merge 608 -R troupe-run/troupe --auto --rebase"
    )


def test_leg_line_escapes_the_name_and_the_next_step() -> None:
    assert runner_capacity.leg_line("a\nb", "50% then\r") == (
        "::error::a%0Ab: no runner (GitHub capacity), not a test failure; 50%25 then%0D"
    )


@pytest.mark.parametrize("event", ["pull_request", "merge_group"])
def test_legs_prints_leg_line_of_the_next_step(
    event: str, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FakeGh(TROUPE_QUEUE_RUN)
    branch = fake.run["head_branch"]
    out = legs_output(fake, capsys, event=event, head_branch=branch, now=NOW)
    leg = runner_capacity.Leg("troupe-run/troupe", TROUPE_QUEUE_RUN, 1, event, branch)
    then = runner_capacity.next_step(leg, NOW)
    assert out == runner_capacity.leg_line("check (macos-latest, Python 3.14)", then) + "\n"


def test_legs_says_nothing_when_no_job_lost_its_runner(capsys: pytest.CaptureFixture[str]) -> None:
    assert legs_output(FakeGh(SUPERSEDED_RUN), capsys) == ""


def test_legs_reports_a_failed_read_as_a_warning_and_exits_0(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.failing.add("/jobs?")
    assert legs_output(fake, capsys).startswith("::warning::runner capacity: couldn't read")


def test_legs_names_annotations_it_couldnt_read(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.failing.add("check-runs/143053795588/")
    out = legs_output(fake, capsys)
    assert "couldn't read the annotations of `guard tests (macos-latest, Python 3.13)`" in out
    assert "::error::" not in out


def test_legs_escapes_a_job_name_that_could_start_a_workflow_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    leg = next(job for job in fake.jobs["jobs"] if job["id"] == 143053795588)
    leg["name"] = "evil\n::add-mask::x%"
    out = legs_output(fake, capsys)
    assert out.count("\n") == 1
    assert "evil%0A::add-mask::x%25" in out


def test_the_capacity_line_legs_writes_is_what_the_re_run_reads_as_a_follower(
    capsys: pytest.CaptureFixture[str],
) -> None:
    line = legs_output(FakeGh(INFRA_QUEUE_RUN), capsys).removeprefix("::error::").strip()
    fake = FakeGh(INFRA_QUEUE_RUN)
    fake.annotate("guard tests", [line])
    assert classified(fake).capacity_only


# --- The command line -------------------------------------------------------------------------


def test_main_runs_rerun_with_its_arguments() -> None:
    fake = pull_request_run()
    args = ["rerun", "--repository", "troupe-run/infrastructure", "--run-id", str(INFRA_QUEUE_RUN)]
    assert runner_capacity.main([*args, "--attempt", "1"], fake) == 0
    assert len(fake.writes) == 1


def test_main_runs_legs_with_its_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh(INFRA_QUEUE_RUN)
    args = ["legs", "--repository", "troupe-run/infrastructure", "--run-id", str(INFRA_QUEUE_RUN)]
    assert runner_capacity.main([*args, "--attempt", "1", "--event", "pull_request"], fake) == 0
    assert "no runner (GitHub capacity)" in capsys.readouterr().out


def test_a_run_whose_aggregate_doesnt_say_why_it_failed_isnt_re_run() -> None:
    # `guard tests` failed with only its exit code, as every aggregate did before `legs` existed.
    fake = FakeGh(INFRA_QUEUE_RUN, event="pull_request", head_branch="pin-script-python")
    runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)
    assert fake.writes == []


def test_a_run_with_more_jobs_than_one_page_isnt_judged_on_part_of_them() -> None:
    fake = pull_request_run()
    fake.jobs["total_count"] = 101
    assert runner_capacity.rerun(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1) == 0
    assert fake.writes == []
    with pytest.raises(runner_capacity.ReadError, match="101 jobs"):
        runner_capacity.read_jobs(fake, "troupe-run/infrastructure", INFRA_QUEUE_RUN, 1)


# --- A check's result: what GitHub reports, and what each means (know-abandoned-legs D1, D4) ---

ABANDONED_QUEUE_RUN = 50935861235  # troupe#889's queue run: GitHub gave `check` LEGS=abandoned


def test_the_known_results_are_githubs_documented_four_and_abandoned() -> None:
    assert runner_capacity.RESULTS == ("success", "failure", "cancelled", "skipped", "abandoned")


@pytest.mark.parametrize("result", ["cancelled", "abandoned"])
def test_a_cancelled_or_abandoned_result_points_at_the_jobs_named_as_no_runner(result: str) -> None:
    problem = runner_capacity.result_problem("the legs'", result)
    assert problem.startswith(f"the legs' result is {result}")
    assert 'named above as "no runner (GitHub capacity)"' in problem
    assert "that line says what happens next" in problem
    assert "isn't one GitHub is known to report" not in problem


def test_an_abandoned_result_says_what_github_means_by_it() -> None:
    problem = runner_capacity.result_problem("the legs'", "abandoned")
    assert "GitHub's result when one of them never got a runner" in problem
    assert runner_capacity.ABANDONED in problem
    assert "GitHub's result" not in runner_capacity.result_problem("the legs'", "cancelled")


def test_a_failed_result_points_at_each_jobs_own_check_and_not_at_capacity() -> None:
    problem = runner_capacity.result_problem("the previews'", "failure")
    assert problem == "the previews' result is failure: each one's own check names what went wrong"


def test_an_empty_result_says_none_was_given() -> None:
    assert runner_capacity.result_problem("the legs'", "") == (
        "the legs' result is empty: the check was given none"
    )


@pytest.mark.parametrize("result", ["timed_out", "success", "skipped", "Abandoned"])
def test_any_other_result_is_refused_naming_it_and_the_five_known(result: str) -> None:
    problem = runner_capacity.result_problem("the legs'", result)
    assert problem == (
        f"the legs' result `{result}` isn't one GitHub is known to report "
        "(success, failure, cancelled, skipped, abandoned)"
    )


def abandoned_queue_run() -> FakeGh:
    return FakeGh(ABANDONED_QUEUE_RUN)  # its recorded annotations: `check` named the leg


def test_an_abandoned_runs_leg_is_never_started_and_its_check_a_follower() -> None:
    found = classified(abandoned_queue_run())
    assert [job.name for job in found.never_started] == ["check (macos-latest, Python 3.15)"]
    assert [job.name for job in found.followers] == ["check"]
    assert found.other == []


def test_an_abandoned_queue_run_takes_the_no_runner_path_and_tells_its_pull_request() -> None:
    fake = abandoned_queue_run()
    found = classified(fake)
    decision = decide(run_of(fake), found, 0, "troupe-run/troupe", NOW)
    assert (decision.action, decision.pull_request) == ("comment", 889)
    assert runner_capacity.rerun(fake, "troupe-run/troupe", ABANDONED_QUEUE_RUN, 1) == 0
    assert [call[:3] for call in fake.writes] == [["pr", "comment", "889"]]


@pytest.mark.parametrize("result", ["cancelled", "abandoned", "failure", "", "timed_out"])
def test_no_results_sentence_reads_as_a_capacity_line_so_it_cant_make_a_check_a_follower(
    result: str,
) -> None:
    """`delivery preview` writes its sentence as an annotation, which `classify` reads (D4)."""
    assert runner_capacity.CAPACITY not in runner_capacity.result_problem("the legs'", result)
