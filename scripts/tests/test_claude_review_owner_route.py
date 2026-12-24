"""A coverage failure names the owner's route past it: reviewing by hand, then merging with
`gh pr merge <n> -R <repo> --rebase --admin`, filled in only from valid values (spec: pr-review, "A
coverage failure names the owner's route past it"; owner, 2026-12-17, on #280)."""

import json
from pathlib import Path

import pytest
from test_claude_review_workflow import SOURCE_UNREAD, run_completed, warnings_and_errors

OWNER_ROUTE = (
    "or have the owner review it by hand and merge it past this check with "
    "`gh pr merge 602 -R troupe-run/infrastructure --rebase --admin`, which only the owner may "
    "run: auto-merge stays blocked on this check until then."
)


@pytest.mark.parametrize(
    "results",
    [
        {"COVERAGE": "incomplete", "CODE": "unread"},
        {"COVERAGE": "unknown", "CODE": "unknown", "UNMEASURED": '"round 1 part 2"'},
    ],
)
def test_a_coverage_failure_names_the_owner_s_route_with_the_pull_request_filled_in(
    tmp_path: Path, results: dict[str, str]
) -> None:
    done = run_completed(tmp_path, **results, NUMBER="602", UNREAD=json.dumps(SOURCE_UNREAD))
    assert done.returncode == 1
    errors = warnings_and_errors(done.stdout)
    assert len(errors) == 1, done.stdout
    # A re-run reads only what earlier attempts left (review-keeps-reading design D4, D6).
    assert (
        "Re-run it with `gh run rerun 41258918187`, which reads only the source and test files "
        "still unread" in errors[0]
    )
    assert errors[0].endswith(OWNER_ROUTE), errors[0]


@pytest.mark.parametrize(
    ("given", "command"),
    [
        ({"NUMBER": ""}, "gh pr merge <n> -R troupe-run/infrastructure --rebase --admin"),
        ({"NUMBER": "60 2"}, "gh pr merge <n> -R troupe-run/infrastructure --rebase --admin"),
        ({"NUMBER": "602; x"}, "gh pr merge <n> -R troupe-run/infrastructure --rebase --admin"),
        (
            {"NUMBER": "602", "REPOSITORY": "someone/else", "HEAD_REPOSITORY": "someone/else"},
            "gh pr merge 602 -R troupe-run/<repo> --rebase --admin",
        ),
        (
            {"NUMBER": "602", "REPOSITORY": "troupe-run/a b", "HEAD_REPOSITORY": "troupe-run/a b"},
            "gh pr merge 602 -R troupe-run/<repo> --rebase --admin",
        ),
        (
            {"NUMBER": "602", "REPOSITORY": "", "HEAD_REPOSITORY": ""},
            "gh pr merge 602 -R troupe-run/<repo> --rebase --admin",
        ),
    ],
)
def test_a_number_or_repository_that_can_t_be_read_is_a_placeholder_in_the_owner_s_route(
    tmp_path: Path, given: dict[str, str], command: str
) -> None:
    done = run_completed(
        tmp_path, COVERAGE="incomplete", CODE="unread", UNREAD=json.dumps(SOURCE_UNREAD), **given
    )
    assert done.returncode == 1
    assert f"`{command}`" in done.stdout, done.stdout
