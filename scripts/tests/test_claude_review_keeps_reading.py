"""The review keeps reading what a session left (spec: pr-review-reading, "A split review's lead
holds no source or test file", "A session that stops early keeps reading in its own job", "A later
pass has its own token and stays the lead's when it is one", "Another pass sees the pull request's
restored files"; review-keeps-reading design D1 to D3, #633).

On troupe#865 and troupe#908 the lead session stopped after about 20 turns in every attempt, having
read 0 to 2 of its 63 to 128 files, so a split review's lead holds no code, and each session's job
reads again what its pass left."""

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conftest import git
from test_claude_review_workflow import (
    PROSE_ONLY,
    Session,
    answer_step,
    lines_of,
    listed,
    merged,
    problems,
    review,
    run_plan,
    run_step,
)


def test_code_that_fits_one_part_stays_with_the_lead_and_its_prose(tmp_path: Path) -> None:
    files = {"a.py": lines_of(30), "b.py": lines_of(30), "README.md": b"r\n"}
    done, _, plan, matrix = run_plan(merged(tmp_path, {}, files))
    assert done.returncode == 0, done.stdout + done.stderr
    assert plan is not None
    assert matrix is not None
    assert plan["assign"] == {"a.py": 1, "b.py": 1, "README.md": 1}
    assert [(m["part"], m["of"]) for m in matrix] == [(1, 1)]


def test_a_split_review_s_lead_holds_the_prose_and_no_code(tmp_path: Path) -> None:
    files = {f"src/m{i:02}.py": lines_of(5) for i in range(26)}
    files["README.md"] = b"r\n"
    done, _, plan, matrix = run_plan(merged(tmp_path, {}, files))
    assert done.returncode == 0, done.stdout + done.stderr
    assert plan is not None
    assert matrix is not None
    # 130 Reads of code: parts of 100 and 30 after the lead, which reads README.md and its diff.
    assert [p["reads"] for p in plan["parts"]] == [2, 100, 30]
    assert [p["max_turns"] for p in plan["parts"]] == [44, 240, 100]
    assert plan["assign"]["README.md"] == 1
    assert {plan["assign"][f"src/m{i:02}.py"] for i in range(20)} == {2}
    assert {plan["assign"][f"src/m{i:02}.py"] for i in range(20, 26)} == {3}
    assert [(m["part"], m["of"]) for m in matrix] == [(1, 3), (2, 3), (3, 3)]
    assert len({m["files_sha256"] for m in matrix}) == 1
    assert len({m["round_sha256"] for m in matrix}) == 1


def test_more_than_three_parts_of_code_make_a_lead_and_three_larger_parts(tmp_path: Path) -> None:
    files = {f"src/m{i:02}.py": lines_of(5) for i in range(80)}
    done, _, plan, _ = run_plan(merged(tmp_path, {}, files))
    assert done.returncode == 0, done.stdout + done.stderr
    assert plan is not None
    assert len(plan["parts"]) == 4
    assert plan["parts"][0]["reads"] == 0
    assert sum(p["reads"] for p in plan["parts"][1:]) == 400
    assert sorted(plan["assign"]) == sorted(files)
    assert 1 not in plan["assign"].values()


def test_a_file_larger_than_a_part_gets_a_part_of_its_own_after_the_lead(tmp_path: Path) -> None:
    files = {"a.py": lines_of(2), "big.py": lines_of(120), "c.py": lines_of(2)}
    done, _, plan, _ = run_plan(merged(tmp_path, {}, files))
    assert done.returncode == 0, done.stdout + done.stderr
    assert plan is not None
    assert plan["assign"] == {"a.py": 2, "big.py": 3, "c.py": 4}
    assert [p["reads"] for p in plan["parts"]] == [0, 2, 120, 2]


def rest_step(pass_: int) -> dict[str, Any]:
    step = next(s for s in review()["jobs"]["review"]["steps"] if s.get("id") == f"rest-{pass_}")
    return step  # type: ignore[no-any-return]


CODE = [listed(f"src/m{i}.py", "added", (f"src/m{i}.py", 10)) for i in range(5)]


def rest(session: Session, pass_: int, part: int = 1) -> tuple[str, str]:
    """Run "Choose what's left to read" after the given pass: its `more` output, and its log."""
    outputs = session.tmp_path / "outputs"
    outputs.write_text("", encoding="utf-8")
    (session.workspace / ".review-diff").mkdir(exist_ok=True)
    if not (session.workspace / ".git").exists():
        # The checkout is a repository; this one's commit has none of the restored paths.
        git(session.workspace, "init", "-q")
        git(session.workspace, "-c", "user.name=T", "-c", "user.email=t@example.com",
            "commit", "-q", "--allow-empty", "-m", "empty")  # fmt: skip
    env = {"GITHUB_OUTPUT": str(outputs), "ROUND": "1", "PART": str(part), "OF": "1",
           "PASS": str(pass_)}  # fmt: skip
    done = run_step(rest_step(pass_), session.tmp_path, session.tmp_path, env)
    assert done.returncode == 0, done.stdout + done.stderr
    said = dict(line.split("=", 1) for line in outputs.read_text(encoding="utf-8").splitlines())
    return said["more"], done.stdout


def told(session: Session) -> dict[str, Any]:
    text = (session.workspace / ".review-diff" / "session.json").read_text(encoding="utf-8")
    return json.loads(text)  # type: ignore[no-any-return]


def test_a_pass_that_left_code_starts_another_over_just_what_it_left(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    for i in range(3):
        session.read(f"src/m{i}.py", range(1, 11))
    session.read("src/m3.py", range(1, 6))
    session.measure(1, 1)
    more, log = rest(session, 1)
    assert more == "true", log
    sent = told(session)
    assert (sent["role"], sent["pass"]) == ("lead", 2)
    assert [e["path"] for e in sent["read"]] == ["src/m3.py", "src/m4.py"]


def test_an_unsplit_lead_s_later_pass_stays_the_lead_with_its_unread_prose(tmp_path: Path) -> None:
    # Checks 2 to 5 can't be measured, so the lead does them again on its later pass (2026-12-24;
    # design D2), and gets back the prose it left, but not the prose it read.
    read_prose = listed("docs/a.md", "added", ("docs/a.md", 4), kind="prose")
    session = Session(tmp_path, [*CODE[:2], PROSE_ONLY, read_prose])
    session.read("src/m0.py", range(1, 11))
    session.read("docs/a.md", range(1, 5))
    session.measure(1, 1)
    assert rest(session, 1)[0] == "true"
    sent = told(session)
    assert sent["role"] == "lead"
    assert [e["path"] for e in sent["read"]] == ["src/m1.py", "README.md"]


def test_a_part_s_later_pass_is_a_follow_up_over_its_code_alone(tmp_path: Path) -> None:
    parts = {"src/m0.py": 2, "src/m1.py": 2, "README.md": 1}
    session = Session(tmp_path, [*CODE[:2], PROSE_ONLY], parts)
    session.session(1, 2)
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 2)
    assert rest(session, 1, part=2)[0] == "true"
    sent = told(session)
    assert (sent["role"], sent["part"]) == ("follow-up", 2)
    assert [e["path"] for e in sent["read"]] == ["src/m1.py"]


def test_a_pass_that_read_its_whole_list_starts_no_other(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    for i in range(5):
        session.read(f"src/m{i}.py", range(1, 11))
    session.measure(1, 1)
    assert rest(session, 1)[0] == "false"
    assert not (session.workspace / ".review-diff" / "session.json").exists()


def test_prose_left_unread_starts_no_pass(tmp_path: Path) -> None:
    session = Session(tmp_path, [CODE[0], PROSE_ONLY])
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 1)
    assert rest(session, 1)[0] == "false"


def test_a_second_pass_that_read_nothing_new_starts_no_third(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 1)
    assert rest(session, 1)[0] == "true"
    # Pass 2 reads again only what pass 1 had read.
    session.messages[(1, 1)] = []
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 1)
    more, log = rest(session, 2)
    assert more == "false"
    assert "Pass 2 read nothing new" in log


def test_a_second_pass_that_read_more_starts_a_third_over_what_s_left(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 1)
    assert rest(session, 1)[0] == "true"
    session.messages[(1, 1)] = []
    session.read("src/m1.py", range(1, 11))
    session.measure(1, 1)
    assert rest(session, 2)[0] == "true"
    assert [e["path"] for e in told(session)["read"]] == ["src/m2.py", "src/m3.py", "src/m4.py"]


def test_the_passes_reads_and_outcomes_count_together(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    session.read("src/m0.py", range(1, 6))
    session.grep("first")
    session.measure(1, 1, outcome="failure")
    session.messages[(1, 1)] = []
    session.read("src/m0.py", range(6, 11))
    session.grep("second")
    session.measure(1, 1)
    record = json.loads((session.kept / "records" / "coverage-1-1.json").read_text("utf-8"))
    assert record["covered"] == {"src/m0.py": list(range(1, 11))}
    assert [s[0] for s in record["searches"]] == ["first", "second"]
    assert (record["status"], record["outcome"]) == ("measured", "success")


def test_a_pass_that_couldn_t_be_measured_keeps_the_earlier_pass_s_reads(tmp_path: Path) -> None:
    session = Session(tmp_path, CODE)
    session.read("src/m0.py", range(1, 11))
    session.measure(1, 1)
    session.measure(1, 1, content="not json")
    record = json.loads((session.kept / "records" / "coverage-1-1.json").read_text("utf-8"))
    assert record["status"] == "measured"
    assert record["covered"] == {"src/m0.py": list(range(1, 11))}


def keep(tmp_path: Path, answer: object, pass_: int) -> None:
    env = {"STRUCTURED_OUTPUT": json.dumps(answer), "ROUND": "1", "PART": "1", "PASS": str(pass_)}
    done = run_step(answer_step(review()), tmp_path, tmp_path, env)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_passes_answers_make_one_summary(tmp_path: Path) -> None:
    keep(tmp_path, {"summary": "First.", "resolve": ["T1"], "retier": []}, 1)
    keep(tmp_path, None, 2)
    retier = {"thread": "T2", "tier": "nit", "title": "t", "reason": "r"}
    keep(tmp_path, {"summary": "Third.", "resolve": ["T3"], "retier": [retier]}, 3)
    kept = tmp_path / "runner-temp" / "review" / "records" / "answer-1-1.json"
    answer = json.loads(kept.read_text(encoding="utf-8"))["answer"]
    assert answer == {
        "summary": "First.\n\n**Pass 3**\n\nThird.",
        "resolve": ["T1", "T3"],
        "retier": [retier],
    }


def test_another_pass_finds_the_pull_request_s_restored_files_as_it_has_them(
    tmp_path: Path,
) -> None:
    base = {"CLAUDE.md": b"base rules\n", ".ripgreprc": b"--hidden\n", "src/m0.py": b"a\n"}
    head = {"CLAUDE.md": b"the pull request's rules\n", ".mcp.json": b"{}\n", ".ripgreprc": None,
            "src/m0.py": b"b\n"}  # fmt: skip
    workspace = merged(tmp_path / "git", base, head)
    session = Session(tmp_path, CODE)
    session.workspace.rmdir()
    workspace.rename(session.workspace)
    # As the action left them: the base's copies in place, and the pull request's under .claude-pr/.
    (session.workspace / "CLAUDE.md").write_bytes(b"base rules\n")
    (session.workspace / ".ripgreprc").write_bytes(b"--hidden\n")
    (session.workspace / ".mcp.json").unlink()
    (session.workspace / ".claude-pr").mkdir()
    session.measure(1, 1)
    assert rest(session, 1)[0] == "true"
    assert (session.workspace / "CLAUDE.md").read_bytes() == b"the pull request's rules\n"
    assert (session.workspace / ".mcp.json").read_bytes() == b"{}\n"
    assert not (session.workspace / ".ripgreprc").exists()
    assert git(session.workspace, "status", "--porcelain", "--untracked-files=no").stdout == ""


def steps_of(w: dict[str, Any]) -> list[dict[str, Any]]:
    return w["jobs"]["review"]["steps"]  # type: ignore[no-any-return]


def by_id(w: dict[str, Any], ident: str) -> dict[str, Any]:
    return next(s for s in steps_of(w) if s.get("id") == ident)


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (lambda w: by_id(w, "review-2").update({"with": {"prompt": "x"}}), "given what pass 1"),
        (lambda w: by_id(w, "review-3").pop("timeout-minutes"), "step timeout isn't 20"),
        (lambda w: by_id(w, "review").pop("timeout-minutes"), "step timeout isn't 45"),
        (lambda w: by_id(w, "review-2").update({"if": "${{ always() }}"}), "not after what's left"),
        (lambda w: by_id(w, "rest-2").update({"if": "${{ !cancelled() }}"}), "pass 2"),
        (lambda w: by_id(w, "rest-1")["env"].update({"PASS": "2"}), "pass 1"),
        (lambda w: steps_of(w).remove(by_id(w, "rest-2")), "review's steps are"),
        (lambda w: by_id(w, "app-token-2").pop("if"), "not after what's left"),
        (lambda w: by_id(w, "app-token-3").update({"id": "app-token"}), "not app-token-3"),
        (lambda w: steps_of(w)[14]["env"].update({"GH_TOKEN": "${{ steps.app-token.outputs.x }}"}),
         "conversations\" (pass 2) is given"),
        (lambda w: steps_of(w)[16]["env"].update(
            {"EXECUTION_FILE": "${{ steps.review.outputs.execution_file }}"}),
         "the denials report (pass 2) is given"),
    ],
)  # fmt: skip
def test_each_way_the_passes_can_go_wrong_is_named(
    change: Callable[[dict[str, Any]], object], said: str
) -> None:
    w = copy.deepcopy(review())
    change(w)
    found = problems(w)
    assert any(said in p for p in found), found
