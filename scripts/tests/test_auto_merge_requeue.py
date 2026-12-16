"""Re-queueing a pull request the merge queue dropped for runner capacity only (spec: auto-merge;
auto-requeue-capacity design; the other causes are in test_auto_merge_requeue_causes.py). Every
test starts from troupe#708's drop on 2026-12-07, as GitHub answered it
(fixtures/auto_merge/troupe-708-requeue.json, provenance.json): the owner queued it, the merge
group's CI lost `check (macos-latest, Python 3.14)` to runner capacity, `check` named it, `guard`
passed and `claude review` was skipped. A read the fixture doesn't hold fails.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

import auto_merge as am
import auto_merge_requeue as rq

pytestmark = pytest.mark.auto_merge

FIXTURE = Path(__file__).parent / "fixtures" / "auto_merge" / "troupe-708-requeue.json"
REPO = "troupe-run/troupe"
NUMBER = 708
HEAD = "bba8f5e686213d3e567d8d24148e502731a901ef"
GROUP = "039cc487f810c75475c0d896ca2e1ffaf10835d7"
BASE = "44c0e3f9c2fd5fa1b421284b502a6f6e6e38c35b"
CI_RUN = 47903718808
GUARD_RUN = 47903718655
LEG = 146922978792
OWNER = "martin-at-hpsgd"
PULL = 'GRAPHQL {"after": null, "name": "troupe", "number": 708, "owner": "troupe-run"}'
TIMELINE = 'GRAPHQL {"last": 100, "name": "troupe", "number": 708, "owner": "troupe-run"}'
QUEUE_ENTRY = 'GRAPHQL {"name": "troupe", "number": 708, "owner": "troupe-run"}'
COMMENTS = f"GET repos/{REPO}/issues/{NUMBER}/comments?per_page=100&page=1"
RUNS = f"GET repos/{REPO}/actions/runs?head_sha={GROUP}&per_page=100&page=1"
JOBS = f"GET repos/{REPO}/actions/runs/{CI_RUN}/attempts/1/jobs?per_page=100"
LEG_NOTES = f"GET repos/{REPO}/check-runs/{LEG}/annotations"
GROUP_COMPARE = f"GET repos/{REPO}/compare/{BASE}...{GROUP}"
PR_COMPARE = f"GET repos/{REPO}/compare/main...{HEAD}"
POST = f"WRITE POST repos/{REPO}/issues/{NUMBER}/comments"
CHECK_RUNS = f"GET repos/{REPO}/commits/{GROUP}/check-runs?per_page=100&page=1"
OWN_RECORD = f"the App has a re-queue record for {HEAD[:7]}: queueing it again is the owner's"
LOST = "`check (macos-latest, Python 3.14)` never got a runner"
FIRST = f"re-queued (1 of 4, no runner): {LOST}"
RULES = am.read_config(Path(__file__).resolve().parents[2]).repositories["troupe"]


@pytest.fixture(scope="module")
def recorded() -> dict[str, Any]:
    tape: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return tape


@pytest.fixture
def tape(recorded: dict[str, Any]) -> dict[str, Any]:
    tape = copy.deepcopy(recorded)
    tape[POST] = {"id": 5001}
    return tape


def pull(tape: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = tape[PULL]["repository"]["pullRequest"]
    return result


def events(tape: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = tape[TIMELINE]["repository"]["pullRequest"]["timelineItems"][
        "nodes"
    ]
    return result


def runs(tape: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = tape[RUNS]["workflow_runs"]
    return result


def make(tape: dict[str, Any]) -> tuple[am.PullRequest, am.Replay]:
    replay = am.Replay(tape)
    return am.PullRequest(replay, "troupe", NUMBER, RULES, lambda _: (0, 0)), replay


def app_comment(head: str, rows: list[tuple[str, str]], ident: int = 77) -> dict[str, Any]:
    """An earlier re-queue record from the App, for ``head``, with a row per (group, kind)."""
    lines = [rq.row(n, group, kind, [], kind) for n, (group, kind) in enumerate(rows, 1)]
    return {
        "id": ident,
        "user": {"login": am.APP_LOGIN},
        "body": f"<!-- auto-merge:requeue {head} -->\nearlier\n" + "\n".join(lines),
    }


def body(write: dict[str, object]) -> str:
    sent = write["body"]
    assert isinstance(sent, dict)
    return str(sent["body"])


# --- 2.1 Finding a drop ---------------------------------------------------------------------------


def test_troupe_708s_timeline_is_a_drop_the_owner_queued(tape: dict[str, Any]) -> None:
    pr, _ = make(tape)
    drop = rq.find_drop(pr)
    assert drop == rq.Drop(GROUP, OWNER, "2026-12-07T19:38:50Z", force_pushed_since=False)


def test_a_removal_by_a_person_isnt_a_drop(tape: dict[str, Any]) -> None:
    events(tape)[-1]["actor"]["login"] = OWNER
    assert rq.find_drop(make(tape)[0]) is None


def test_a_removal_for_another_reason_isnt_a_drop(tape: dict[str, Any]) -> None:
    events(tape)[-1]["reason"] = "merge_conflict"
    assert rq.find_drop(make(tape)[0]) is None


def test_a_queueing_after_the_removal_isnt_a_drop(tape: dict[str, Any]) -> None:
    events(tape).append(
        {"__typename": "AddedToMergeQueueEvent", "createdAt": "2026-12-07T21:00:00Z", "actor": {}}
    )
    assert rq.find_drop(make(tape)[0]) is None


def test_a_removal_with_no_queueing_in_the_window_isnt_a_drop(tape: dict[str, Any]) -> None:
    removed = events(tape)[-1]
    events(tape)[:] = [removed]
    assert rq.find_drop(make(tape)[0]) is None


def test_a_force_push_after_the_queueing_is_seen(tape: dict[str, Any]) -> None:
    events(tape).insert(
        -1, {"__typename": "HeadRefForcePushedEvent", "createdAt": "2026-12-07T19:50:00Z"}
    )
    drop = rq.find_drop(make(tape)[0])
    assert drop is not None
    assert drop.force_pushed_since


def test_a_force_push_before_the_queueing_isnt_counted(tape: dict[str, Any]) -> None:
    events(tape).insert(
        0, {"__typename": "HeadRefForcePushedEvent", "createdAt": "2026-12-07T13:00:00Z"}
    )
    drop = rq.find_drop(make(tape)[0])
    assert drop is not None
    assert not drop.force_pushed_since


# --- 2.2 Judging the group ------------------------------------------------------------------------


def test_troupe_708s_group_lost_only_its_macos_leg(tape: dict[str, Any]) -> None:
    found = rq.judge_group(make(tape)[0], GROUP)
    assert found.not_at_fault
    assert found.never_started == ["`check (macos-latest, Python 3.14)`"]
    assert found.base == BASE
    assert {name for name, _ in found.runs} == {"guard", "claude review", "CI"}


def test_a_job_that_ran_and_failed_beside_the_leg_isnt_capacity(tape: dict[str, Any]) -> None:
    passed = next(job for job in tape[JOBS]["jobs"] if job["conclusion"] == "success")
    passed["conclusion"] = "failure"
    tape[f"GET repos/{REPO}/check-runs/{passed['id']}/annotations"] = []
    found = rq.judge_group(make(tape)[0], GROUP)
    assert not found.not_at_fault
    assert f"`{passed['name']}` in `CI`" in found.other


def test_another_run_that_failed_isnt_capacity(tape: dict[str, Any]) -> None:
    guard = next(run for run in runs(tape) if run["id"] == GUARD_RUN)
    guard["conclusion"] = "failure"
    tape[f"GET repos/{REPO}/actions/runs/{GUARD_RUN}/attempts/1/jobs?per_page=100"] = {
        "total_count": 0,
        "jobs": [],
    }
    found = rq.judge_group(make(tape)[0], GROUP)
    assert not found.not_at_fault
    assert "`guard` ended failure with no failed job" in found.other


def test_a_group_still_running_isnt_judged_yet(tape: dict[str, Any]) -> None:
    next(run for run in runs(tape) if run["id"] == GUARD_RUN)["status"] = "in_progress"
    pr, replay = make(tape)
    assert not rq.judge_group(pr, GROUP).not_at_fault
    outcome = rq.requeue(pr, "on")
    assert outcome == rq.Outcome(
        True, "dropped from the queue; its group's runs haven't all finished"
    )
    assert replay.writes == []


def test_annotations_that_cant_be_read_arent_capacity(tape: dict[str, Any]) -> None:
    tape[LEG_NOTES] = {"__error__": "HTTP 502"}
    assert not rq.judge_group(make(tape)[0], GROUP).not_at_fault


def test_a_run_of_another_pull_requests_group_isnt_capacity(tape: dict[str, Any]) -> None:
    runs(tape)[0]["head_branch"] = f"gh-readonly-queue/main/pr-709-{BASE}"
    assert not rq.judge_group(make(tape)[0], GROUP).not_at_fault


def test_a_comment_claiming_capacity_counts_for_nothing(tape: dict[str, Any]) -> None:
    """troupe#708 carries rerun-capacity's comment; with a test failure in the group it isn't
    re-queued all the same."""
    assert any("runner capacity" in c["body"] for c in tape[COMMENTS])
    passed = next(job for job in tape[JOBS]["jobs"] if job["conclusion"] == "success")
    passed["conclusion"] = "failure"
    tape[f"GET repos/{REPO}/check-runs/{passed['id']}/annotations"] = []
    pr, replay = make(tape)
    outcome = rq.requeue(pr, "on")
    assert not outcome.handled
    assert outcome.line.startswith("dropped for failed checks, not re-queued: ")
    assert replay.writes == []


def test_a_failed_check_that_isnt_an_actions_job_isnt_capacity(tape: dict[str, Any]) -> None:
    dco = next(c for c in tape[CHECK_RUNS]["check_runs"] if c["name"] == "DCO")
    dco["conclusion"] = "failure"
    found = rq.judge_group(make(tape)[0], GROUP)
    assert not found.not_at_fault
    assert "check `DCO` is failure" in found.other


def test_a_timeline_that_cant_be_read_leaves_it_to_the_safe_pr_rule(tape: dict[str, Any]) -> None:
    tape[TIMELINE] = {"__error__": "HTTP 502"}
    pr, replay = make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(
        False, "its merge-queue timeline couldn't be read: HTTP 502"
    )
    assert replay.writes == []


# --- 3.1 The exact head -------------------------------------------------------------------------


def test_troupe_708s_head_is_the_one_that_was_queued(tape: dict[str, Any]) -> None:
    pr, _ = make(tape)
    drop = rq.find_drop(pr)
    assert drop is not None
    assert rq.mismatch(pr, drop, BASE) is None


def mismatched(tape: dict[str, Any]) -> str | None:
    pr, _ = make(tape)
    drop = rq.find_drop(pr)
    assert drop is not None
    return rq.mismatch(pr, drop, BASE)


def test_a_force_push_since_the_queueing_doesnt_match(tape: dict[str, Any]) -> None:
    events(tape).insert(
        -1, {"__typename": "HeadRefForcePushedEvent", "createdAt": "2026-12-07T20:20:00Z"}
    )
    assert mismatched(tape) == "it was force-pushed after it was queued"


def test_a_commit_pushed_since_doesnt_match(tape: dict[str, Any]) -> None:
    ours = tape[PR_COMPARE]
    extra = copy.deepcopy(ours["commits"][-1])
    extra["commit"]["message"] = "fix: one more thing"
    ours["commits"].append(extra)
    ours["total_commits"] += 1
    assert mismatched(tape) == "its commits differ from the dropped group's"


def test_an_amended_commit_with_the_same_message_and_date_doesnt_match(
    tape: dict[str, Any],
) -> None:
    changed = next(f for f in tape[PR_COMPARE]["files"] if "patch" in f)
    changed["patch"] += "\n+one more line"
    assert mismatched(tape) == "its changes differ from the dropped group's"


def test_moved_hunks_alone_still_match(tape: dict[str, Any]) -> None:
    changed = next(f for f in tape[PR_COMPARE]["files"] if f.get("patch", "").startswith("@@"))
    first, rest = changed["patch"].split("\n", 1)
    changed["patch"] = "@@ -900,7 +900,8 @@" + first.split("@@", 2)[2] + "\n" + rest
    assert mismatched(tape) is None


def test_a_truncated_compare_doesnt_match(tape: dict[str, Any]) -> None:
    tape[GROUP_COMPARE]["total_commits"] = 400
    assert mismatched(tape) == "a compare is too large to read whole"


def test_a_compare_that_cant_be_read_doesnt_match(tape: dict[str, Any]) -> None:
    tape[PR_COMPARE] = {"__error__": "HTTP 500"}
    why = mismatched(tape)
    assert why is not None
    assert why.startswith("the group and the pull request couldn't be compared")


def test_a_pushed_head_isnt_requeued_and_says_why(tape: dict[str, Any]) -> None:
    events(tape).insert(
        -1, {"__typename": "HeadRefForcePushedEvent", "createdAt": "2026-12-07T20:20:00Z"}
    )
    pr, replay = make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(
        False,
        "dropped for a reason not its own, but not re-queued: "
        "it was force-pushed after it was queued",
    )
    assert replay.writes == []


# --- 4.1 and 4.2 The record, the cap and acting --------------------------------------------------


def test_on_records_then_requeues_the_head_by_its_sha(tape: dict[str, Any]) -> None:
    pr, replay = make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(True, FIRST)
    comment, enqueue = replay.writes
    assert comment["path"] == f"repos/{REPO}/issues/{NUMBER}/comments"
    text = body(comment)
    assert text.startswith(f"<!-- auto-merge:requeue {HEAD} -->\n")
    assert f"<!-- requeue-group {GROUP} requeued no-runner -->" in text
    assert f"re-queued (1 of 4); {LOST}" in text
    assert f"[CI](https://github.com/{REPO}/actions/runs/{CI_RUN})" in text
    assert enqueue == {
        "graphql": "enqueuePullRequest",
        "variables": {"id": pull(tape)["id"], "head": HEAD},
    }


def test_the_second_drop_updates_the_same_comment(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(app_comment(HEAD, [("a" * 40, "requeued")]))
    pr, replay = make(tape)
    assert rq.requeue(pr, "on").line == f"re-queued (2 of 4, no runner): {LOST}"
    comment, _ = replay.writes
    assert comment["method"] == "PATCH"
    assert comment["path"] == f"repos/{REPO}/issues/comments/77"
    assert body(comment).count("<!-- requeue-group ") == 2


def test_a_fifth_drop_reaches_the_cap_and_queues_nothing(tape: dict[str, Any]) -> None:
    rows = [("a" * 40, "requeued"), ("b" * 40, "refused"), ("c" * 40, "requeued")]
    tape[COMMENTS].append(app_comment(HEAD, [*rows, ("d" * 40, "dry-run")]))
    pr, replay = make(tape)
    assert rq.requeue(pr, "on") == rq.Outcome(
        True, f"dropped again ({LOST}); the no runner cap of 4 is reached"
    )
    (comment,) = replay.writes
    text = body(comment)
    assert f"<!-- requeue-group {GROUP} cap no-runner -->" in text
    assert f"Re-queue it by hand with `gh pr merge {NUMBER} -R {REPO} --auto --rebase`." in text


def test_two_runs_after_one_drop_requeue_once(tape: dict[str, Any]) -> None:
    """Through act(), as a run does: the second run leaves the head alone, by both paths."""
    pr, replay = make(tape)
    assert am.act(pr, "on") == FIRST
    written = body(replay.writes[0])
    again = copy.deepcopy(tape)
    again[COMMENTS].append({"id": 5001, "user": {"login": am.APP_LOGIN}, "body": written})
    pr, replay = make(again)
    assert am.act(pr, "on") == (
        f"queued once per head: {OWN_RECORD} (drop of {GROUP[:7]} already handled)"
    )
    assert replay.writes == []


def test_past_the_cap_the_safe_pr_rule_doesnt_queue_it_either(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(
        app_comment(HEAD, [("a" * 40, "requeued"), ("b" * 40, "requeued"), (GROUP, "cap")])
    )
    pr, replay = make(tape)
    assert am.act(pr, "on").startswith(f"queued once per head: {OWN_RECORD}")
    assert replay.writes == []


def test_a_real_failure_after_a_capacity_requeue_isnt_queued_again(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(app_comment(HEAD, [("a" * 40, "requeued")]))
    passed = next(job for job in tape[JOBS]["jobs"] if job["conclusion"] == "success")
    passed["conclusion"] = "failure"
    tape[f"GET repos/{REPO}/check-runs/{passed['id']}/annotations"] = []
    pr, replay = make(tape)
    assert am.act(pr, "on").startswith(
        f"queued once per head: {OWN_RECORD} (dropped for failed checks, not re-queued: "
    )
    assert replay.writes == []


def test_a_new_head_counts_from_nothing(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(app_comment("c" * 40, [("a" * 40, "requeued"), ("b" * 40, "requeued")]))
    pr, replay = make(tape)
    assert rq.requeue(pr, "on").line == FIRST
    assert replay.writes[0]["method"] == "POST"


def test_a_record_written_by_anyone_but_the_app_counts_for_nothing(tape: dict[str, Any]) -> None:
    forged = app_comment(HEAD, [(GROUP, "requeued"), ("b" * 40, "requeued")])
    forged["user"] = {"login": "github-actions[bot]"}
    tape[COMMENTS].append(forged)
    assert rq.requeue(make(tape)[0], "on").line == FIRST


def test_dry_run_records_and_queues_nothing(tape: dict[str, Any]) -> None:
    pr, replay = make(tape)
    assert rq.requeue(pr, "dry-run").line == f"dropped ({LOST}): would have re-queued (dry-run)"
    (comment,) = replay.writes
    assert f"would have re-queued (1 of 4; {LOST}); dry-run, so nothing was" in body(comment)


def test_a_dry_run_drop_is_left_alone_once_the_switch_is_on(tape: dict[str, Any]) -> None:
    """Design D5: a dry-run row marks its drop handled, so neither path queues that head."""
    tape[COMMENTS].append(app_comment(HEAD, [(GROUP, "dry-run")]))
    pr, replay = make(tape)
    assert am.act(pr, "on") == (
        f"queued once per head: {OWN_RECORD} (drop of {GROUP[:7]} already handled)"
    )
    assert replay.writes == []


def test_a_dry_run_row_counts_toward_the_cap(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(app_comment(HEAD, [("a" * 40, "dry-run")]))
    assert rq.requeue(make(tape)[0], "on").line == f"re-queued (2 of 4, no runner): {LOST}"


def test_a_refusal_is_recorded_and_the_run_is_red(tape: dict[str, Any]) -> None:
    tape["MUTATION enqueuePullRequest"] = {"__error__": "Pull request is not mergeable"}
    tape[QUEUE_ENTRY] = {"repository": {"pullRequest": {"mergeQueueEntry": None}}}
    pr, replay = make(tape)
    with pytest.raises(am.AutoMergeError, match="GitHub refused the re-queue: Pull request is"):
        rq.requeue(pr, "on")
    first, _, correction = replay.writes
    assert first["method"] == "POST"
    assert correction["path"] == f"repos/{REPO}/issues/comments/5001"
    text = body(correction)
    assert f"<!-- requeue-group {GROUP} refused no-runner -->" in text
    assert "GitHub refused the re-queue: Pull request is not mergeable" in text
    assert f"`gh pr merge {NUMBER} -R {REPO} --auto --rebase`" in text


def test_a_refusal_counts_toward_the_cap(tape: dict[str, Any]) -> None:
    tape[COMMENTS].append(app_comment(HEAD, [(c * 40, "refused") for c in "abcd"]))
    assert rq.requeue(make(tape)[0], "on").line.endswith("the no runner cap of 4 is reached")


def test_a_refusal_with_it_in_the_queue_counts_as_requeued(tape: dict[str, Any]) -> None:
    tape["MUTATION enqueuePullRequest"] = {"__error__": "timeout"}
    tape[QUEUE_ENTRY] = {"repository": {"pullRequest": {"mergeQueueEntry": {"id": "x"}}}}
    pr, replay = make(tape)
    assert rq.requeue(pr, "on").line == "re-queued (GitHub answered timeout, but it's in the queue)"
    assert len(replay.writes) == 2


def test_a_refusal_whose_record_has_no_id_is_still_red(tape: dict[str, Any]) -> None:
    tape[POST] = None
    tape["MUTATION enqueuePullRequest"] = {"__error__": "nope"}
    tape[QUEUE_ENTRY] = {"repository": {"pullRequest": {"mergeQueueEntry": None}}}
    with pytest.raises(am.AutoMergeError, match="its record couldn't be written"):
        rq.requeue(make(tape)[0], "on")


def test_a_refusal_whose_queue_cant_be_read_is_recorded_as_refused(tape: dict[str, Any]) -> None:
    tape["MUTATION enqueuePullRequest"] = {"__error__": "nope"}
    tape[QUEUE_ENTRY] = {"__error__": "HTTP 502"}
    pr, replay = make(tape)
    with pytest.raises(am.AutoMergeError, match="couldn't be read: HTTP 502"):
        rq.requeue(pr, "on")
    text = body(replay.writes[-1])
    assert f"<!-- requeue-group {GROUP} refused no-runner -->" in text
    assert "It's back in the queue" not in text


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"labels": {"nodes": [{"name": "hold"}]}}, "it has the `hold` label"),
        ({"isDraft": True}, "it's closed or a draft"),
        ({"mergeable": "CONFLICTING"}, "it conflicts with main, or GitHub hasn't worked out"),
        ({"baseRefName": "release"}, "it doesn't target main"),
    ],
)
def test_held_draft_conflicting_or_off_main_isnt_requeued(
    tape: dict[str, Any], change: dict[str, Any], why: str
) -> None:
    pull(tape).update(change)
    pr, replay = make(tape)
    outcome = rq.requeue(pr, "on")
    assert not outcome.handled
    assert why in outcome.line
    assert replay.writes == []


# --- 4.3 From act() -----------------------------------------------------------------------------


def test_act_requeues_an_owner_queued_drop(tape: dict[str, Any]) -> None:
    pr, replay = make(tape)
    assert am.act(pr, "on") == FIRST
    assert [w.get("graphql") for w in replay.writes] == [None, "enqueuePullRequest"]


def test_act_requeues_a_drop_the_app_queued(tape: dict[str, Any]) -> None:
    """Not "re-queueing it is the owner's": the capacity path comes before the safe-PR rule."""
    added = events(tape)[-2]
    added["actor"] = {"login": "troupe-run-merge"}
    tape[COMMENTS].append(
        {"id": 9, "user": {"login": am.APP_LOGIN}, "body": f"<!-- auto-merge:queued {HEAD} -->"}
    )
    pr, _ = make(tape)
    assert am.act(pr, "on") == FIRST


def test_hold_takes_a_requeued_pull_request_out_of_the_queue(tape: dict[str, Any]) -> None:
    pull(tape).update(mergeQueueEntry={"id": "e"}, labels={"nodes": [{"name": "hold"}]})
    tape[COMMENTS].append(app_comment(HEAD, [(GROUP, "requeued")]))
    pr, replay = make(tape)
    assert am.act(pr, "on") == "held: taken out of the queue the App put it in"
    assert replay.writes == [
        {"graphql": "dequeuePullRequest", "variables": {"id": pull(tape)["id"]}}
    ]


def test_hold_leaves_an_entry_the_app_didnt_requeue(tape: dict[str, Any]) -> None:
    """A record past the cap: the owner re-queued it by hand, so `hold` is the owner's to act on."""
    pull(tape).update(mergeQueueEntry={"id": "e"}, labels={"nodes": [{"name": "hold"}]})
    tape[COMMENTS].append(app_comment(HEAD, [(GROUP, "cap")]))
    pr, replay = make(tape)
    assert am.act(pr, "on") == "already in the queue"
    assert replay.writes == []


def test_hold_leaves_an_entry_the_owner_put_back_past_the_cap(tape: dict[str, Any]) -> None:
    pull(tape).update(mergeQueueEntry={"id": "e"}, labels={"nodes": [{"name": "hold"}]})
    rows = [*((c * 40, "requeued") for c in "abcd"), (GROUP, "cap")]
    tape[COMMENTS].append(app_comment(HEAD, rows))
    pr, replay = make(tape)
    assert am.act(pr, "on") == "already in the queue"
    assert replay.writes == []


def test_off_does_nothing(tape: dict[str, Any]) -> None:
    """The switch is read before any pull request (auto_merge.run); `off` judges none."""
    replay = am.Replay(
        {
            **{
                f"GET repos/troupe-run/{r}/actions/variables/AUTO_MERGE": {"value": "off"}
                for r in am.REPOSITORIES
            }
        }
    )
    lines: list[str] = []
    config = am.read_config(Path(__file__).resolve().parents[2])
    assert am.run(replay, config, lambda _: (0, 0), lines.append) == 0
    assert replay.writes == []
