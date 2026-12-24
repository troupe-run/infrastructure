"""Past its 4 immediate re-queues, a head dropped for no runner is re-queued once an hour, until a
day after its first re-queue, and waits between them with no record row (spec: auto-merge;
pace-capacity-retries design D6). Each test starts from troupe#708's drop, as
test_auto_merge_requeue.py's do, with the App's record holding 4 re-queues: the first at 01:25 on
2026-12-24 (the comment's `created_at`) and the latest at 02:00 (its `updated_at`), as troupe#908's
would have in the 2026-12-23 outage.
"""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from typing import Any

import pytest
from test_auto_merge_requeue import (
    COMMENTS,
    FIXTURE,
    GROUP,
    HEAD,
    LOST,
    OWN_RECORD,
    POST,
    app_comment,
    body,
    events,
    make,
    pull,
)

import auto_merge as am
import auto_merge_requeue as rq

pytestmark = pytest.mark.auto_merge

FIRST_REQUEUE = "2026-12-24T01:25:00Z"
LATEST_REQUEUE = "2026-12-24T02:00:00Z"
FOUR = [
    ("a" * 40, "requeued"),
    ("b" * 40, "requeued"),
    ("c" * 40, "refused"),
    ("d" * 40, "requeued"),
]


@pytest.fixture(scope="module")
def recorded() -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return loaded


@pytest.fixture
def tape(recorded: dict[str, Any]) -> dict[str, Any]:
    """troupe#708's tape, as test_auto_merge_requeue.py's own fixture gives it."""
    fresh = copy.deepcopy(recorded)
    fresh[POST] = {"id": 5001}
    return fresh


def at(hour: int, minute: int, day: int = 24) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


def past_the_cap(tape: dict[str, Any], **times: str | None) -> dict[str, Any]:
    """The App's record with 4 re-queues counted, stamped as GitHub stamps a comment."""
    comment = app_comment(HEAD, FOUR)
    comment.update({"created_at": FIRST_REQUEUE, "updated_at": LATEST_REQUEUE, **times})
    tape[COMMENTS].append(comment)
    return tape


def test_a_fifth_drop_40_minutes_after_the_4th_re_queue_waits_with_no_row(
    tape: dict[str, Any],
) -> None:
    pr, replay = make(past_the_cap(tape))
    assert rq.requeue(pr, "on", at(2, 40)) == rq.Outcome(
        True,
        f"dropped again ({LOST}); past the no runner cap of 4, it's re-queued hourly: "
        "after 2026-12-24 03:00 UTC",
    )
    assert replay.writes == []


def test_a_waiting_drop_is_judged_again_by_the_next_run(tape: dict[str, Any]) -> None:
    past_the_cap(tape)
    for now in (at(2, 40), at(2, 55)):
        pr, replay = make(tape)
        assert "re-queued hourly: after 2026-12-24 03:00 UTC" in rq.requeue(pr, "on", now).line
        assert replay.writes == []
    pr, _ = make(tape)
    assert not rq.read_record(pr).has(GROUP)


def test_the_drop_falls_due_an_hour_after_the_latest_re_queue(tape: dict[str, Any]) -> None:
    pr, replay = make(past_the_cap(tape))
    outcome = rq.requeue(pr, "on", at(3, 7))
    assert outcome == rq.Outcome(
        True, f"re-queued (hourly, until 2026-12-25 01:25 UTC, no runner): {LOST}"
    )
    comment, enqueue = replay.writes
    assert comment["method"] == "PATCH"
    text = body(comment)
    assert f"<!-- requeue-group {GROUP} requeued no-runner -->" in text
    assert f"re-queued (hourly, until 2026-12-25 01:25 UTC); {LOST}" in text
    assert enqueue["graphql"] == "enqueuePullRequest"
    assert enqueue["variables"] == {"id": pull(tape)["id"], "head": HEAD}


def test_a_day_after_the_first_re_queue_the_cap_row_hands_it_to_the_owner(
    tape: dict[str, Any],
) -> None:
    past_the_cap(tape, updated_at="2026-12-25T00:30:00Z")
    pr, replay = make(tape)
    assert rq.requeue(pr, "on", at(1, 25, day=25)) == rq.Outcome(
        True, f"dropped again ({LOST}); the no runner cap of 4 is reached"
    )
    (comment,) = replay.writes
    assert f"<!-- requeue-group {GROUP} cap no-runner -->" in body(comment)
    assert "Re-queue it by hand with `gh pr merge 708 -R troupe-run/troupe --auto --rebase`." in (
        body(comment)
    )


def test_a_record_github_gave_no_creation_time_is_past_the_hourly_re_queues(
    tape: dict[str, Any],
) -> None:
    past_the_cap(tape, created_at=None, updated_at=None)
    pr, _ = make(tape)
    assert rq.requeue(pr, "on", at(3, 7)).line.endswith("the no runner cap of 4 is reached")


def test_a_record_with_no_update_time_counts_from_its_creation(tape: dict[str, Any]) -> None:
    past_the_cap(tape, updated_at=None)
    pr, replay = make(tape)
    assert "re-queued (hourly" in rq.requeue(pr, "on", at(2, 26)).line
    assert len(replay.writes) == 2


def test_the_hourly_re_queue_follows_the_dry_run_switch(tape: dict[str, Any]) -> None:
    pr, replay = make(past_the_cap(tape))
    assert rq.requeue(pr, "dry-run", at(3, 7)).line == (
        f"dropped ({LOST}): would have re-queued (dry-run)"
    )
    (comment,) = replay.writes
    assert "would have re-queued (hourly, until 2026-12-25 01:25 UTC;" in body(comment)


@pytest.mark.parametrize(
    "change",
    [{"labels": {"nodes": [{"name": "hold"}]}}, {"isDraft": True}],
    ids=["hold", "draft"],
)
def test_hold_or_a_draft_while_waiting_stops_it(
    tape: dict[str, Any], change: dict[str, Any]
) -> None:
    pull(past_the_cap(tape)).update(change)
    pr, replay = make(tape)
    outcome = rq.requeue(pr, "on", at(3, 7))
    assert not outcome.handled
    assert replay.writes == []


def test_a_force_push_while_waiting_stops_it(tape: dict[str, Any]) -> None:
    events(past_the_cap(tape)).insert(
        -1, {"__typename": "HeadRefForcePushedEvent", "createdAt": "2026-12-07T20:20:00Z"}
    )
    pr, replay = make(tape)
    assert "force-pushed after it was queued" in rq.requeue(pr, "on", at(3, 7)).line
    assert replay.writes == []


def test_a_real_failure_while_waiting_isnt_queued_again(tape: dict[str, Any]) -> None:
    past_the_cap(tape)
    jobs = next(
        value for key, value in tape.items() if key.endswith("/attempts/1/jobs?per_page=100")
    )
    passed = next(job for job in jobs["jobs"] if job["conclusion"] == "success")
    passed["conclusion"] = "failure"
    tape[f"GET repos/troupe-run/troupe/check-runs/{passed['id']}/annotations"] = []
    pr, replay = make(tape)
    assert am.act(pr, "on").startswith(
        f"queued once per head: {OWN_RECORD} (dropped for failed checks, not re-queued: "
    )
    assert replay.writes == []


def test_a_flaky_leg_isnt_paced() -> None:
    record = rq.Record(77, [], at(1, 25), at(2, 0))
    assert rq.pace(record, rq.FLAKY, at(3, 7)) == ("cap", None)


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (at(2, 59), ("wait", at(3, 0))),
        (at(3, 0), ("due", at(1, 25, day=25))),
        (at(1, 24, day=25), ("due", at(1, 25, day=25))),
        (at(1, 25, day=25), ("cap", None)),
    ],
)
def test_the_pace_turns_at_an_hour_and_ends_at_a_day(
    now: datetime, expected: tuple[str, datetime | None]
) -> None:
    record = rq.Record(77, [], at(1, 25), at(2, 0))
    assert rq.pace(record, rq.NO_RUNNER, now) == expected
