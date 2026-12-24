"""The hourly sweep re-runs a run whose only failures never got a runner, until 24 hours after its
first attempt, and leaves every other run alone (spec: runner-capacity; pace-capacity-retries
design D3, D4).

troupe run 51329846292 (troupe#908) is replayed as it stood after attempt 3 at 13:14 on
2026-12-23, from fixtures/runner-capacity (its README says how it was read). A test that needs
another value changes that one field."""

import copy
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import pytest

import runner_capacity
import runner_capacity_sweep
from runner_capacity_sweep import sweep

FIXTURES = Path(__file__).parent / "fixtures" / "runner-capacity"
REPO = "troupe-run/troupe"
RUN = 51329846292
HEAD = "2ac6efa603fa151a6fa1ebc3670b69edb1bd5442"
# An hour and a half after attempt 3 finished, and well within a day of attempt 1 (12:15:46).
NOW = datetime(2026, 12, 23, 14, 41, tzinfo=UTC)
RERUN = ["api", "-X", "POST", f"repos/{REPO}/actions/runs/{RUN}/rerun-failed-jobs"]


def load(name: str) -> Any:  # noqa: ANN401 (JSON)
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FakeGh:
    """Serves the listings, the newest run, the pull requests, the jobs and annotations. Records
    every call, and fails a path containing any part in `failing`."""

    def __init__(self) -> None:
        self.recorded: dict[str, Any] = load("troupe-51329846292-run.json")
        self.runs: dict[str, list[dict[str, Any]]] = {"failure": [self.recorded], "cancelled": []}
        self.totals: dict[str, int] = {}
        self.jobs = {RUN: load("troupe-51329846292-jobs.json")}
        self.newest: dict[int, int] = {}
        self.pulls: list[dict[str, Any]] = [{"number": 908, "head": {"sha": HEAD}}]
        self.failing: set[str] = set()
        # A path part, and the stderr gh prints when GitHub refuses that call.
        self.refusals: dict[str, str] = {}
        self.calls: list[list[str]] = []

    @property
    def run(self) -> dict[str, Any]:
        """The recorded run, as listed: a test changes its fields in place."""
        return self.recorded

    def __call__(self, args: list[str]) -> str:
        self.calls.append(args)
        path = args[-1]
        if any(part in path for part in self.failing):
            raise runner_capacity.ReadError(f"HTTP 500 for {path}")
        for part, stderr in self.refusals.items():
            if part in path:
                raise runner_capacity.ReadError(stderr.strip())
        if "-X" in args:
            return ""
        return json.dumps(self.read(path.removeprefix(f"repos/{REPO}/")))

    def read(self, rest: str) -> Any:  # noqa: ANN401 (JSON)
        if match := re.fullmatch(
            r"actions/runs\?status=(\w+)&created=([^&]+)&per_page=100&page=(\d+)", rest
        ):
            conclusion, page = match.group(1), int(match.group(3))
            listed = self.runs[conclusion][(page - 1) * 100 : page * 100]
            total = self.totals.get(conclusion, len(self.runs[conclusion]))
            return {"total_count": total, "workflow_runs": listed}
        if match := re.fullmatch(r"actions/workflows/(\d+)/runs\?.*", rest):
            number = self.newest.get(int(match.group(1)), self.run["run_number"])
            return {"workflow_runs": [{"run_number": number}]}
        if rest.startswith("pulls?state=open&head="):
            return self.pulls
        if match := re.fullmatch(r"actions/runs/(\d+)/attempts/\d+/jobs\?per_page=100", rest):
            return self.jobs[int(match.group(1))]
        if match := re.fullmatch(r"check-runs/(\d+)/annotations", rest):
            return load(f"troupe-annotations-{match.group(1)}.json")
        raise AssertionError(f"unexpected read: {rest}")

    @property
    def writes(self) -> list[list[str]]:
        return [call for call in self.calls if "-X" in call]


def swept(fake: FakeGh, capsys: pytest.CaptureFixture[str], now: datetime = NOW) -> tuple[int, str]:
    status = sweep(fake, REPO, now)
    return status, capsys.readouterr().out


# --- The hourly re-run (design D3, D4) ----------------------------------------------------------


def test_troupe_908s_run_after_its_third_attempt_is_re_run_by_the_sweep(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    status, out = swept(fake, capsys)
    assert status == 0
    assert fake.writes == [RERUN]
    assert (
        "no runner (GitHub capacity): re-ran 1 job as attempt 4, hourly until 2026-12-24 12:15 UTC "
        "(`check (macos-latest, Python 3.15)`)"
    ) in out


def test_an_attempt_that_finished_10_minutes_ago_waits_for_the_next_sweep(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    _, out = swept(fake, capsys, now=datetime(2026, 12, 23, 13, 24, tzinfo=UTC))
    assert fake.writes == []
    assert "finished under 30 minutes ago: the next sweep" in out


@pytest.mark.parametrize("attempt", [1, 3, 9])
def test_a_capacity_only_run_25_hours_after_attempt_1_isnt_re_run_and_says_by_hand(
    capsys: pytest.CaptureFixture[str], attempt: int
) -> None:
    # The bound counts from attempt 1, whatever the attempt number (#655, the orchestrator's check).
    fake = FakeGh()
    fake.run["run_attempt"] = attempt
    fake.run["updated_at"] = "2026-12-24T12:30:00Z"
    status, out = swept(fake, capsys, now=datetime(2026, 12, 24, 13, 16, tzinfo=UTC))
    assert status == 0
    assert fake.writes == []
    assert (
        "1 job never got a runner, and the hourly re-runs have ended: re-run by hand with "
        f"`gh run rerun {RUN} -R {REPO} --failed`"
    ) in out


def test_the_bound_is_exactly_24_hours_after_attempt_1(capsys: pytest.CaptureFixture[str]) -> None:
    created = datetime(2026, 12, 23, 12, 15, 46, tzinfo=UTC)
    fake = FakeGh()
    fake.run["updated_at"] = "2026-12-24T11:00:00Z"
    swept(fake, capsys, now=created + timedelta(hours=24) - timedelta(seconds=1))
    assert fake.writes == [RERUN]
    fake = FakeGh()
    fake.run["updated_at"] = "2026-12-24T11:00:00Z"
    swept(fake, capsys, now=created + timedelta(hours=24))
    assert fake.writes == []


def test_the_listing_reaches_back_past_the_bound_so_an_ended_run_is_named() -> None:
    fake = FakeGh()
    sweep(fake, REPO, NOW)
    listing = next(call[-1] for call in fake.calls if "actions/runs?status=failure" in call[-1])
    assert "created=" + "%3E%3D2026-12-22T12%3A41%3A00Z" in listing
    assert unquote(listing.split("created=")[1].split("&")[0]) == ">=2026-12-22T12:41:00Z"


def test_a_run_with_a_real_failure_on_its_latest_attempt_isnt_re_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    jobs = fake.jobs[RUN]["jobs"]
    leg = next(job for job in jobs if job["name"].startswith("check (macos"))
    leg.update(
        conclusion="failure",
        runner_id=1000073999,
        steps=[{"name": "test", "conclusion": "failure"}],
    )
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert "no job in its latest attempt lost its runner" in out


def test_a_run_whose_other_failure_isnt_capacity_isnt_re_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    jobs = fake.jobs[RUN]["jobs"]
    linux = next(job for job in jobs if job["name"].startswith("check (ubuntu"))
    linux["conclusion"] = "failure"
    fake.failing.add(f"check-runs/{linux['id']}/")  # unreadable, so it counts as another failure
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert "didn't pass for another reason" in out


# --- What isn't the sweep's (design D3) ---------------------------------------------------------


@pytest.mark.parametrize(
    "fields",
    [
        {"event": "merge_group", "head_branch": f"gh-readonly-queue/main/pr-908-{HEAD}"},
        {"path": ".github/workflows/rerun-capacity.yml", "name": "rerun-capacity"},
        {"path": ".github/workflows/auto-merge.yml", "name": "auto-merge"},
        {"conclusion": "startup_failure"},
        {"status": "in_progress"},
    ],
)
def test_runs_the_sweep_doesnt_judge_are_passed_over_with_no_read(
    capsys: pytest.CaptureFixture[str], fields: dict[str, str]
) -> None:
    fake = FakeGh()
    fake.run.update(fields)
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert all("actions/runs?status=" in call[-1] for call in fake.calls)
    assert "Judged 0 of 1 runs" in out


def test_a_superseded_run_isnt_re_run(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    fake.newest[fake.run["workflow_id"]] = fake.run["run_number"] + 1
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert "a newer run of `CI` exists for its branch" in out


@pytest.mark.parametrize(
    "pulls",
    [[], [{"number": 908, "head": {"sha": "0" * 40}}]],
    ids=["closed or merged", "head moved"],
)
def test_a_pull_request_run_no_open_pull_request_is_at_isnt_re_run(
    capsys: pytest.CaptureFixture[str], pulls: list[dict[str, Any]]
) -> None:
    fake = FakeGh()
    fake.pulls = pulls
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert "no open pull request is at its head any more" in out


def test_the_pull_request_is_looked_up_by_its_branchs_owner_and_name() -> None:
    fake = FakeGh()
    fake.run["head_repository"] = {"owner": {"login": "a-fork"}}
    sweep(fake, REPO, NOW)
    pulls = next(call[-1] for call in fake.calls if "/pulls?" in call[-1])
    assert pulls.endswith("pulls?state=open&head=a-fork%3Aremove-gates&per_page=10")


def test_a_push_run_on_main_needs_no_pull_request(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    fake.run.update(event="push", head_branch="main")
    fake.pulls = []
    swept(fake, capsys)
    assert fake.writes == [RERUN]
    assert not any("/pulls?" in call[-1] for call in fake.calls)


def test_a_dependabot_run_on_attempt_1_is_re_run(capsys: pytest.CaptureFixture[str]) -> None:
    # The completion judge skips it (a read-only token); the sweep's scheduled token can re-run it.
    fake = FakeGh()
    fake.run.update(
        run_attempt=1,
        head_branch="dependabot/uv/ruff-0.15.0",
        actor={"login": "dependabot[bot]"},
        triggering_actor={"login": "dependabot[bot]"},
    )
    swept(fake, capsys)
    assert fake.writes == [RERUN]


def test_attempt_1_the_judge_missed_is_re_run_as_attempt_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    fake.run["run_attempt"] = 1
    _, out = swept(fake, capsys)
    assert fake.writes == [RERUN]
    assert "re-ran 1 job as attempt 2" in out


def test_its_latest_attempts_jobs_are_judged() -> None:
    fake = FakeGh()
    sweep(fake, REPO, NOW)
    assert any(
        call[-1].endswith(f"actions/runs/{RUN}/attempts/3/jobs?per_page=100") for call in fake.calls
    )


def test_a_cancelled_run_is_listed_and_judged_too(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    fake.runs["cancelled"] = fake.runs.pop("failure")
    fake.runs["failure"] = []
    fake.runs["cancelled"][0]["conclusion"] = "cancelled"
    swept(fake, capsys)
    assert fake.writes == [RERUN]


def test_a_run_listed_twice_is_judged_once(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    fake.runs["cancelled"] = [copy.deepcopy(fake.run)]
    swept(fake, capsys)
    assert fake.writes == [RERUN]


# --- Reads and writes that fail -----------------------------------------------------------------


def test_more_runs_than_three_pages_warns_that_the_oldest_arent_judged(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    other = {**fake.run, "conclusion": "failure", "event": "merge_group"}
    fake.runs["failure"] = [{**other, "id": n} for n in range(300)]
    fake.totals["failure"] = 340
    _, out = swept(fake, capsys)
    assert "::warning::340 failure runs in the last 26 hours, more than the 300" in out
    pages = [call[-1] for call in fake.calls if "status=failure" in call[-1]]
    assert [page[-1] for page in pages] == ["1", "2", "3"]


def test_a_short_page_ends_the_listing() -> None:
    fake = FakeGh()
    sweep(fake, REPO, NOW)
    assert [call[-1][-6:] for call in fake.calls if "actions/runs?status=" in call[-1]] == [
        "page=1",
        "page=1",
    ]


def test_a_failed_listing_re_runs_nothing_and_exits_1(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    fake.failing.add("actions/runs?status=")
    status, out = swept(fake, capsys)
    assert status == 1
    assert fake.writes == []
    assert "Couldn't list the runs to judge" in out


def test_one_unreadable_run_is_a_line_and_the_next_is_still_judged(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    broken = {**copy.deepcopy(fake.run), "id": 1, "workflow_id": 7}
    fake.runs["failure"].insert(0, broken)
    fake.failing.add("workflows/7/")
    status, out = swept(fake, capsys)
    assert status == 0
    assert "run 1, attempt 3: couldn't read it, so it isn't re-run: HTTP 500" in out
    assert fake.writes == [RERUN]


def test_a_run_missing_the_owner_of_its_branch_isnt_re_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    del fake.run["head_repository"]
    _, out = swept(fake, capsys)
    assert fake.writes == []
    assert "the owner of its branch's repository is missing" in out


def test_a_re_run_github_refuses_exits_1_after_judging_the_rest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    second = {**copy.deepcopy(fake.run), "id": 2}
    fake.jobs[2] = fake.jobs[RUN]
    fake.runs["failure"].append(second)
    fake.failing.add(f"runs/{RUN}/rerun-failed-jobs")
    status, out = swept(fake, capsys)
    assert status == 1
    assert f"Re-running run {RUN} failed: HTTP 500" in out
    assert fake.calls[-1] == ["api", "-X", "POST", f"repos/{REPO}/actions/runs/2/rerun-failed-jobs"]


ALREADY_RUNNING = (FIXTURES / "rerun-already-running.stderr").read_text(encoding="utf-8")


def test_a_run_another_sweep_re_ran_first_is_a_line_not_a_failure(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Two completions start two sweeps seconds apart, and both find troupe run 51329846292 due:
    GitHub refuses the second re-run with the probe's real answer (design D3)."""
    fake = FakeGh()
    fake.refusals[f"runs/{RUN}/rerun-failed-jobs"] = ALREADY_RUNNING
    status, out = swept(fake, capsys)
    assert status == 0
    assert f"Run {RUN} is already re-running: another sweep re-ran it first." in out
    assert "Re-running run" not in out


def test_any_other_refusal_still_exits_1_after_judging_the_rest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeGh()
    second = {**copy.deepcopy(fake.run), "id": 2}
    fake.jobs[2] = fake.jobs[RUN]
    fake.runs["failure"].append(second)
    fake.refusals[f"runs/{RUN}/rerun-failed-jobs"] = (
        "gh: Resource not accessible by integration (HTTP 403)"
    )
    status, out = swept(fake, capsys)
    assert status == 1
    assert f"Re-running run {RUN} failed: gh: Resource not accessible" in out
    assert fake.calls[-1] == ["api", "-X", "POST", f"repos/{REPO}/actions/runs/2/rerun-failed-jobs"]


def test_the_refusal_this_reads_is_the_one_github_gave() -> None:
    assert runner_capacity_sweep.ALREADY_RUNNING in ALREADY_RUNNING


def test_main_sweeps_its_repository(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeGh()
    assert runner_capacity_sweep.main(["sweep", "--repository", REPO], fake, NOW) == 0
    assert fake.writes == [RERUN]
    assert "Judged 1 of 1 runs" in capsys.readouterr().out
