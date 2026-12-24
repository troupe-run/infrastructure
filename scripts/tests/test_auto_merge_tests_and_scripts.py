"""Test lines past the line limit, and infrastructure's unprotected scripts (spec: auto-merge, "Test
lines don't count toward the line limit"; auto-merge-protected, "A repository's unprotected list
lifts only its own entries"; merge-app-tests-and-scripts design D1, D3, D4; #586, #587).

The size tests start from troupe-run/troupe#735, #771 and #796 as GitHub answered for them on
2026-12-17 (fixtures/auto_merge, provenance.json), made open and mergeable. #796's complexity isn't
on its tape, since it's measured on a clone: the tests give the (16, 41) its judge measured, as
#771's give its (18, 96). The protected tests start from infrastructure#478, a person's pull
request. A read the fixture doesn't hold fails the test.
"""

import base64
import copy
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest

import auto_merge as am

pytestmark = pytest.mark.auto_merge

FIXTURES = Path(__file__).parent / "fixtures" / "auto_merge"
CONFIG = am.read_config(Path(__file__).resolve().parents[2])
MEASURED = {735: (0, 0), 771: (18, 96), 796: (16, 41)}
"""What each pull request's judge measured on its clone when it was recorded."""


def _key(tape: Mapping[str, object], prefix: str, middle: str) -> str:
    found = [k for k in tape if k.startswith(prefix) and middle in k]
    assert len(found) == 1, (prefix, middle, found)
    return found[0]


def opened(repository: str, number: int) -> dict[str, Any]:
    """The recorded pull request, open and mergeable, as it was before it merged."""
    path = FIXTURES / f"{repository}-{number}.json"
    tape: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    pull = tape[_key(tape, "GRAPHQL", f'"number": {number}')]["repository"]["pullRequest"]
    pull.update(state="OPEN", mergeable="MERGEABLE", mergeQueueEntry=None, isDraft=False)
    return tape


def with_files(tape: dict[str, Any], number: int, files: list[dict[str, Any]]) -> dict[str, Any]:
    """The tape with its pull request's changed files replaced."""
    tape = copy.deepcopy(tape)
    tape[_key(tape, "GET", f"/pulls/{number}/files")] = files
    pull = tape[_key(tape, "GRAPHQL", f'"number": {number}')]["repository"]["pullRequest"]
    pull["changedFiles"] = len(files)
    return tape


def pull_request(
    tape: Mapping[str, object],
    repository: str,
    number: int,
    rules: am.Rules | None = None,
    measure: Callable[[am.PullRequest], tuple[int, int]] | None = None,
) -> am.PullRequest:
    rules = rules or CONFIG.repositories[repository]
    measured = MEASURED.get(number, (0, 0))
    return am.PullRequest(
        am.Replay(tape), repository, number, rules, measure or (lambda _: measured)
    )


def size_of(tape: Mapping[str, object], number: int, rules: am.Rules | None = None) -> am.Check:
    return am.size(pull_request(tape, "troupe", number, rules))


def before_this_change(repository: str) -> am.Rules:
    """The repository's rules with no test files, as main judged before #586."""
    return am.Rules(**{**CONFIG.repositories[repository].__dict__, "tests": ()})


def file(name: str, lines: int = 10, **more: object) -> dict[str, Any]:
    return {"filename": name, "status": "modified", "additions": lines, "deletions": 0, **more}


# --- #586: test lines ----------------------------------------------------------------------------


def test_troupe_735_only_tests_past_the_old_limit_is_queued() -> None:
    verdict = am.judge(pull_request(opened("troupe", 735), "troupe", 735))
    assert verdict.error is None, verdict.error
    assert verdict.qualified, verdict.line()
    (size,) = [c for c in verdict.checks if c.name == "size"]
    assert size.saw.startswith("lines 0/800 (+1442/1600 test), files 10/30")


def test_troupe_735_was_refused_on_lines_before_this_change() -> None:
    check = size_of(opened("troupe", 735), 735, before_this_change("troupe"))
    assert not check.ok
    assert check.saw == "lines 1442 > 800"


def test_troupe_771_source_past_the_limit_isnt_queued() -> None:
    check = size_of(opened("troupe", 771), 771)
    assert not check.ok
    assert check.saw.startswith("lines 2347 > 800")


def test_troupe_771_was_refused_on_lines_before_this_change_too() -> None:
    check = size_of(opened("troupe", 771), 771, before_this_change("troupe"))
    assert not check.ok
    assert check.saw.startswith("lines 2634 > 800")


def test_troupe_796_is_still_refused_on_complexity_with_its_tests_left_out() -> None:
    tape = opened("troupe", 796)
    check = size_of(tape, 796)
    assert not check.ok
    assert check.saw == "max complexity 16 > 15; complexity increase 41 > 40"
    verdict = am.judge(pull_request(tape, "troupe", 796))
    assert not verdict.qualified
    assert verdict.checks[-1].name == "size"


def test_test_files_still_count_toward_the_file_limit() -> None:
    files = [file(f"packages/troupe/tests/unit/test_{n}.py", 1) for n in range(40)]
    check = size_of(with_files(opened("troupe", 735), 735, files), 735)
    assert not check.ok
    assert check.saw == "files 40 > 30"


def test_a_source_file_renamed_into_a_tests_directory_counts_as_source() -> None:
    moved = file(
        "packages/troupe/tests/unit/helpers.py",
        900,
        status="renamed",
        previous_filename="packages/troupe/src/troupe/core/helpers.py",
    )
    check = size_of(with_files(opened("troupe", 735), 735, [moved]), 735)
    assert not check.ok
    assert check.saw.startswith("lines 900 > 800")


def test_a_test_renamed_within_tests_counts_as_a_test() -> None:
    moved = file(
        "packages/troupe/tests/unit/test_new.py",
        900,
        status="renamed",
        previous_filename="packages/troupe/tests/unit/test_old.py",
    )
    check = size_of(with_files(opened("troupe", 735), 735, [moved]), 735)
    assert check.ok, check.saw
    assert check.saw.startswith("lines 0/800 (+900/1600 test)")


def test_a_pull_request_with_no_tests_reports_no_test_lines() -> None:
    check = size_of(with_files(opened("troupe", 735), 735, [file("a.py", 5)]), 735)
    assert check.saw.startswith("lines 5/800, files 1/30")


def test_a_protected_test_file_stays_protected() -> None:
    tape = with_files(
        opened("troupe", 735), 735, [file("packages/troupe/tests/unit/test_credentials.py")]
    )
    check = am.protected(pull_request(tape, "troupe", 735))
    assert not check.ok
    assert "test_credentials.py" in check.saw


# --- #587: infrastructure's unprotected list -----------------------------------------------------


def protected_check(*paths: str, rules: am.Rules | None = None) -> am.Check:
    tape = with_files(opened("infrastructure", 478), 478, [file(p) for p in paths])
    return am.protected(pull_request(tape, "infrastructure", 478, rules))


@pytest.mark.parametrize(
    "path",
    [
        "scripts/mutation_locator_check.py",
        "scripts/tests/test_auto_merge.py",
        "scripts/tests/fixtures/auto_merge/troupe-735.json",
        "scripts/claude_settings.py",
        "scripts/dependabot_config.py",
        "scripts/generated_files.py",
        "scripts/watched-schedules.json",
    ],
)
def test_an_infrastructure_change_to_an_unprotected_path_isnt_protected(path: str) -> None:
    check = protected_check(path)
    assert check.ok, check.saw


@pytest.mark.parametrize(
    "path",
    [
        "scripts/auto_merge_git.py",  # runs with the merge App's key
        "scripts/mutation_report.py",  # delivered
        "scripts/plan_checks.py",  # beside the plan's secrets
        "scripts/new_helper.py",  # new, and named nowhere
        "scripts/guard.py",  # a default entry
        "scripts/check-paths.toml",  # a default entry
        ".agents/skills/openspec-propose/SKILL.md",  # delivered
    ],
)
def test_an_infrastructure_change_to_another_script_or_a_delivered_skill_is_protected(
    path: str,
) -> None:
    check = protected_check(path)
    assert not check.ok
    assert check.saw == f"changes {path}"


def test_infrastructure_478_as_recorded_is_still_refused_for_the_guard() -> None:
    verdict = am.judge_every(pull_request(opened("infrastructure", 478), "infrastructure", 478))
    failed = [(c.name, c.saw) for c in verdict.checks if not c.ok]
    assert failed == [("protected", "changes scripts/guard.py")]


def test_infrastructure_478_without_the_guard_is_queued() -> None:
    """Its docs, OpenSpec change and tests only: what an infrastructure test-only change looks
    like."""
    tape = opened("infrastructure", 478)
    listed = tape[_key(tape, "GET", "/pulls/478/files")]
    tape = with_files(tape, 478, [f for f in listed if f["filename"] != "scripts/guard.py"])
    verdict = am.judge(pull_request(tape, "infrastructure", 478))
    assert verdict.error is None, verdict.error
    assert verdict.qualified, verdict.line()


def test_a_pattern_in_unprotected_never_lifts_a_default_entry() -> None:
    rules = am.Rules(
        **{**CONFIG.repositories["infrastructure"].__dict__, "unprotected": ("scripts/*.py",)}
    )
    assert not rules.is_protected("scripts/auto_merge.py")
    check = protected_check("scripts/guard.py", "scripts/quality_gates.py", rules=rules)
    assert not check.ok
    assert check.saw == "changes scripts/guard.py, scripts/quality_gates.py"


def test_unprotected_never_lifts_a_delivered_file() -> None:
    tape = with_files(opened("troupe", 735), 735, [file("scripts/tests/test_x.py")])
    key = _key(tape, "GET", "/contents/.github/guard-delivery.json")
    listing = json.loads(base64.b64decode(tape[key]["content"]).decode("utf-8"))
    listing["files"].append("scripts/tests/test_x.py")
    tape[key] = {"content": base64.b64encode(json.dumps(listing).encode()).decode()}
    rules = am.Rules(
        **{
            **CONFIG.repositories["troupe"].__dict__,
            "protected": (*CONFIG.repositories["troupe"].protected, "scripts/**"),
            "own_protected": (*CONFIG.repositories["troupe"].own_protected, "scripts/**"),
            "unprotected": ("scripts/tests/**",),
        }
    )
    check = am.protected(pull_request(tape, "troupe", 735, rules))
    assert not check.ok
    assert check.saw == "changes scripts/tests/test_x.py"


def test_unprotected_lifts_a_rename_only_when_both_names_are_lifted() -> None:
    moved = file(
        "scripts/tests/helper.py", status="renamed", previous_filename="scripts/auto_merge_git.py"
    )
    tape = with_files(opened("infrastructure", 478), 478, [moved])
    check = am.protected(pull_request(tape, "infrastructure", 478))
    assert not check.ok
    assert check.saw == "changes scripts/auto_merge_git.py"
