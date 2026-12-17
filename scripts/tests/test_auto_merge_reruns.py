"""A re-run by the org's own automation isn't a push (spec: auto-merge, "A re-run by the org's own
automation isn't a push"; merge-app-reruns-and-actions design D1; #585).

The person's-path tests start from troupe-run/troupe#734 as GitHub answered for it on 2026-12-17
(fixtures/auto_merge, provenance.json), made open and mergeable: its CI run was re-run by
rerun-capacity, as `github-actions[bot]` on attempt 2, and nothing else about it stopped it. The
Dependabot-path tests start from troupe#579. A read the fixture doesn't hold fails the test.
"""

import copy
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

import auto_merge as am
import auto_merge_runs

pytestmark = pytest.mark.auto_merge

FIXTURES = Path(__file__).parent / "fixtures" / "auto_merge"
CONFIG = am.read_config(Path(__file__).resolve().parents[2])
AUTHOR = "martin-at-hpsgd"
RERUNNER = "github-actions[bot]"


def _load(name: str) -> dict[str, Any]:
    tape: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return tape


def _key(tape: Mapping[str, object], prefix: str, middle: str) -> str:
    found = [k for k in tape if k.startswith(prefix) and middle in k]
    assert len(found) == 1, (prefix, middle, found)
    return found[0]


RECORDED = _load("troupe-734")


@pytest.fixture
def tape() -> dict[str, Any]:
    """troupe#734, open and mergeable, as it was before it merged."""
    tape = copy.deepcopy(RECORDED)
    pull = tape[_key(tape, "GRAPHQL", '"number": 734')]["repository"]["pullRequest"]
    pull.update(state="OPEN", mergeable="MERGEABLE", mergeQueueEntry=None, isDraft=False)
    return tape


def runs(tape: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = tape[_key(tape, "GET", "/actions/runs?head_sha=")][
        "workflow_runs"
    ]
    return result


def rerun(tape: dict[str, Any]) -> dict[str, Any]:
    """The run rerun-capacity re-ran: CI, attempt 2, triggered by github-actions[bot]."""
    (found,) = [r for r in runs(tape) if r["triggering_actor"]["login"] == RERUNNER]
    return found


def judged(tape: Mapping[str, object], rules: am.Rules | None = None) -> am.Verdict:
    rules = rules or CONFIG.repositories["troupe"]
    return am.judge(am.PullRequest(am.Replay(tape), "troupe", 734, rules, lambda _: (0, 0)))


def refused_for_push(tape: Mapping[str, object], saw: str) -> None:
    verdict = judged(tape)
    assert verdict.error is None, verdict.error
    assert not verdict.qualified
    assert verdict.checks[-1].name == "pushed by the author", verdict.line()
    assert saw in verdict.checks[-1].saw, verdict.checks[-1].saw


# --- The person's path ----------------------------------------------------------------------------


def test_the_recorded_run_was_re_run_by_rerun_capacity_on_its_second_attempt(
    tape: dict[str, Any],
) -> None:
    run = rerun(tape)
    assert (run["name"], run["run_attempt"], run["actor"]["login"]) == ("CI", 2, AUTHOR)


def test_a_check_re_run_by_rerun_capacity_is_queued(tape: dict[str, Any]) -> None:
    verdict = judged(tape)
    assert verdict.error is None, verdict.error
    assert verdict.qualified, verdict.line()
    pushed = next(c for c in verdict.checks if c.name == "pushed by the author")
    assert pushed.saw.endswith(f"started by the author {AUTHOR}; re-run by {RERUNNER}")


def test_with_no_rerunners_listed_the_same_re_run_is_refused(tape: dict[str, Any]) -> None:
    rules = CONFIG.repositories["troupe"]
    verdict = judged(tape, am.Rules(**{**rules.__dict__, "rerunners": ()}))
    assert not verdict.qualified
    assert verdict.checks[-1].name == "pushed by the author"
    assert RERUNNER in verdict.checks[-1].saw


def test_a_run_pushed_by_someone_else_is_refused_whoever_re_ran_it(tape: dict[str, Any]) -> None:
    rerun(tape)["actor"] = {"login": "someone-else"}
    refused_for_push(tape, "someone-else")


def test_a_first_attempt_triggered_by_a_rerunner_is_refused(tape: dict[str, Any]) -> None:
    rerun(tape)["run_attempt"] = 1
    refused_for_push(tape, RERUNNER)


@pytest.mark.parametrize("attempt", [None, "2", True, 0])
def test_a_re_run_whose_attempt_cant_be_read_is_refused(
    tape: dict[str, Any], attempt: object
) -> None:
    run = rerun(tape)
    if attempt is None:
        del run["run_attempt"]
    else:
        run["run_attempt"] = attempt
    refused_for_push(tape, RERUNNER)


def test_a_re_run_by_a_person_who_isnt_the_author_is_refused(tape: dict[str, Any]) -> None:
    rerun(tape)["triggering_actor"] = {"login": "the-owner"}
    refused_for_push(tape, "the-owner")


def test_a_re_run_by_another_of_the_orgs_apps_is_refused(tape: dict[str, Any]) -> None:
    rerun(tape)["triggering_actor"] = {"login": "troupe-run-merge[bot]"}
    refused_for_push(tape, "troupe-run-merge[bot]")


# --- The Dependabot path --------------------------------------------------------------------------


def dependabot_started(change: Mapping[str, object]) -> am.Check:
    tape = copy.deepcopy(_load("troupe-579"))
    head = tape[_key(tape, "GRAPHQL", '"number": 579')]["repository"]["pullRequest"]["headRefOid"]
    first = tape[_key(tape, "GET", f"/actions/runs?head_sha={head}")]["workflow_runs"][0]
    first.update(change)
    pr = am.PullRequest(
        am.Replay(tape),
        "troupe",
        579,
        CONFIG.repositories["troupe"],
        lambda _: (0, 0),
        am.ReplayGit(tape),
    )
    (check,) = [c for c in am.judge_every(pr).checks if c.name == "started by Dependabot"]
    return check


def test_on_the_dependabot_path_a_re_run_by_rerun_capacity_holds() -> None:
    check = dependabot_started({"triggering_actor": {"login": RERUNNER}, "run_attempt": 3})
    assert check.ok, check.saw
    assert check.saw.endswith(f"started by Dependabot; re-run by {RERUNNER}")


def test_on_the_dependabot_path_a_first_attempt_triggered_by_a_rerunner_is_refused() -> None:
    check = dependabot_started({"triggering_actor": {"login": RERUNNER}, "run_attempt": 1})
    assert not check.ok
    assert RERUNNER in check.saw


def test_on_the_dependabot_path_a_re_run_of_someone_elses_push_is_refused() -> None:
    check = dependabot_started(
        {"actor": {"login": "someone-else"}, "triggering_actor": {"login": RERUNNER},
         "run_attempt": 2}
    )  # fmt: skip
    assert not check.ok
    assert "someone-else" in check.saw


# --- Who counts as having started one run ---------------------------------------------------------

LOGINS = st.sampled_from([AUTHOR, RERUNNER, "someone-else", "troupe-run-merge[bot]"])


@given(
    actor=LOGINS,
    triggering=LOGINS,
    attempt=st.one_of(st.integers(-1, 4), st.none(), st.booleans(), st.text(max_size=2)),
)
def test_only_a_listed_rerunners_re_run_leaves_out_its_triggering_actor(
    actor: str, triggering: str, attempt: object
) -> None:
    run = {"actor": {"login": actor}, "triggering_actor": {"login": triggering},
           "run_attempt": attempt}  # fmt: skip
    accounts, was_rerun = auto_merge_runs.starters(run, (RERUNNER,))
    expected = (
        triggering == RERUNNER
        and actor != RERUNNER
        and isinstance(attempt, int)
        and not isinstance(attempt, bool)
        and attempt > 1
    )
    assert was_rerun is expected
    assert accounts == ({actor} if expected else {actor, triggering})


def test_an_unreadable_actor_is_named_as_none_and_never_allowed() -> None:
    run = {"actor": None, "triggering_actor": {"login": RERUNNER}, "run_attempt": 2}
    ok, saw = auto_merge_runs.started([run], (AUTHOR,), (RERUNNER,), "0" * 40, "the author")
    assert not ok
    assert "None" in saw
