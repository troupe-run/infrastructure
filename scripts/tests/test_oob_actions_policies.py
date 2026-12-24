"""The Actions event policy drift check (spec: oob-drift; plan-pr-members design D6): the policy
that lets pull_request_target run tofu-pr-plan.yml, and that file only. Split from test_oob.py for
size; it uses that file's fake GitHub."""

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from oob_support import ci_token, no_policies_token  # noqa: F401 (an autouse fixture)
from test_oob import (
    POLICIES,
    POLICY_PATH,
    PROJECTS,
    REPORT,
    RUN,
    TYPES,
    fake_github,
    make_oob_dir,
    refused,
)

import oob


@pytest.fixture
def oob_dir(tmp_path: Path) -> Path:
    return make_oob_dir(tmp_path)


@pytest.mark.oob
def test_the_declared_policy_allows_only_pull_request_target_for_the_plan_workflow() -> None:
    declared = json.loads((oob.OOB / oob.ACTIONS_POLICIES).read_text())
    assert declared == POLICIES
    assert len(declared) == 1
    policy = declared[0]
    assert policy["source_type"] == "Repository"
    assert policy["source"] == "troupe-run/infrastructure"
    assert policy["enforcement"] == "active"
    assert policy["conditions"]["workflow_path"]["include"] == [
        ".github/workflows/tofu-pr-plan.yml"
    ]
    assert policy["rules"] == [
        {
            "type": "restrict_action_events",
            "parameters": {"allowed_events": ["pull_request_target"]},
        }
    ]


def test_the_policy_as_declared_is_no_difference(oob_dir: Path) -> None:
    assert RUN(fake_github(TYPES, PROJECTS, []), oob_dir) == []


def test_a_deleted_policy_is_a_difference(oob_dir: Path) -> None:
    found = RUN(fake_github(TYPES, PROJECTS, [], policies=[]), oob_dir)
    assert found == ["actions policies: 'pull request plan' is declared but missing on GitHub"]


def test_a_policy_widened_to_every_workflow_is_a_difference(oob_dir: Path) -> None:
    widened = json.loads(json.dumps(POLICIES))
    widened[0]["conditions"]["workflow_path"]["include"] = [".github/workflows/*.yml"]
    found = RUN(fake_github(TYPES, PROJECTS, [], policies=widened), oob_dir)
    assert len(found) == 1
    assert found[0].startswith("actions policies: 'pull request plan' conditions is")


def test_a_policy_allowing_another_event_is_a_difference(oob_dir: Path) -> None:
    widened = json.loads(json.dumps(POLICIES))
    widened[0]["rules"][0]["parameters"]["allowed_events"].append("workflow_run")
    found = RUN(fake_github(TYPES, PROJECTS, [], policies=widened), oob_dir)
    assert len(found) == 1
    assert "'pull request plan' rules is" in found[0]


def test_an_undeclared_policy_such_as_an_org_one_is_a_difference(oob_dir: Path) -> None:
    extra = {**POLICIES[0], "name": "org wide", "source_type": "Organization"}
    found = RUN(fake_github(TYPES, PROJECTS, [], policies=[*POLICIES, extra]), oob_dir)
    assert found == ["actions policies: 'org wide' is on GitHub but not declared"]


def test_a_refused_policy_read_is_unreadable_naming_the_check_and_the_permission(
    oob_dir: Path,
) -> None:
    failures: dict[str, BaseException] = {
        "actions/policies": refused("gh: Resource not accessible by integration (HTTP 403)")
    }
    report = REPORT(fake_github(TYPES, PROJECTS, [], failures=failures), oob_dir)
    assert report.differences == []
    assert len(report.unreadable) == 1
    assert report.unreadable[0].startswith("actions policies: couldn't read")
    assert "HTTP 403" in report.unreadable[0]
    assert "Administration write" in report.unreadable[0]
    assert oob.POLICIES_TOKEN in report.unreadable[0]
    assert "actions policies" not in report.ran


def test_the_policy_read_asks_for_policies_from_every_level() -> None:
    assert "has_parents=true" in oob.ACTIONS_POLICIES_GH_ARGS[1]
    assert "X-GitHub-Api-Version: 2026-03-10" in oob.ACTIONS_POLICIES_GH_ARGS


def test_each_listed_policy_is_read_by_its_link_for_its_conditions_and_rules(
    oob_dir: Path,
) -> None:
    calls: list[list[str]] = []
    oob.run(fake_github(TYPES, PROJECTS, calls), oob_dir, root=oob_dir)
    reads = [call for call in calls if POLICY_PATH + "/" in call[1]]
    assert [call[1] for call in reads] == [f"{POLICY_PATH}/0"]
    assert "conditions" in reads[0][-1]
    assert "rules" in reads[0][-1]


def test_a_policy_link_outside_github_s_api_is_unreadable(oob_dir: Path) -> None:
    def fetch(args: list[str]) -> Any:  # noqa: ANN401 (JSON)
        if "/actions/policies?" in args[1]:
            return [{"name": "x", "href": "https://example.com/x"}]
        return fake_github(TYPES, PROJECTS, [])(args)

    report = REPORT(fetch, oob_dir)
    assert any(line.startswith("actions policies: a policy's link") for line in report.unreadable)


def test_a_refused_read_of_one_policy_is_unreadable(oob_dir: Path) -> None:
    failures: dict[str, BaseException] = {
        f"{POLICY_PATH}/0": refused("gh: Resource not accessible by integration (HTTP 403)")
    }
    report = REPORT(fake_github(TYPES, PROJECTS, [], failures=failures), oob_dir)
    assert [line.split(":")[0] for line in report.unreadable] == ["actions policies"]
    assert "Administration" in report.unreadable[0]


@pytest.mark.parametrize(
    "args",
    [
        oob.ACTIONS_POLICIES_GH_ARGS,
        oob.policy_gh_args(
            "https://api.github.com/repos/troupe-run/infrastructure/actions/policies/1"
        ),
    ],
    ids=["list", "get"],
)
def test_each_policy_read_is_a_read(args: list[str]) -> None:
    """As test_oob's test_every_github_call_is_a_read, which counts `-H` as a write flag: the only
    header here is the API version, so that pair is set aside and the rest checked the same way."""
    assert args[0] == "api"
    index = args.index("-H")
    assert args[index : index + 2] == oob.ACTIONS_POLICIES_VERSION
    rest = args[:index] + args[index + 2 :]
    write_flags = {"-X", "--method", "-F", "--field", "--input", "-H", "-f", "--raw-field"}
    assert not write_flags & set(rest)


# drift-policy-token design D2: the policy token reads the policies, and nothing else does or is.


def is_policy_read(args: list[str]) -> bool:
    return POLICY_PATH in args[1]


def test_only_the_policy_reads_go_to_the_policy_fetch(oob_dir: Path) -> None:
    main_calls: list[list[str]] = []
    policy_calls: list[list[str]] = []
    report = oob.run(
        fake_github(TYPES, PROJECTS, main_calls),
        oob_dir,
        root=oob_dir,
        policies_fetch=fake_github(TYPES, PROJECTS, policy_calls),
    )
    assert report.unreadable == []
    assert "actions policies" in report.ran
    assert [call[1] for call in policy_calls] == [
        oob.ACTIONS_POLICIES_GH_ARGS[1],
        f"{POLICY_PATH}/0",
    ]
    assert policy_calls[1] == oob.policy_gh_args(f"{oob.API}{POLICY_PATH}/0")
    assert main_calls
    assert not any(is_policy_read(call) for call in main_calls)


def test_without_a_policy_fetch_the_policies_are_read_like_every_other_check(
    oob_dir: Path,
) -> None:
    calls: list[list[str]] = []
    oob.run(fake_github(TYPES, PROJECTS, calls), oob_dir, root=oob_dir)
    assert [call[1] for call in calls if is_policy_read(call)] == [
        oob.ACTIONS_POLICIES_GH_ARGS[1],
        f"{POLICY_PATH}/0",
    ]


class FakeRun:
    """subprocess.run as gh sees it: records each call's environment and answers JSON."""

    def __init__(self) -> None:
        self.envs: list[dict[str, str] | None] = []

    def __call__(self, cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:  # noqa: ANN401
        self.envs.append(kwargs.get("env"))
        return subprocess.CompletedProcess(cmd, 0, "[]", "")


def test_gh_gives_a_token_to_that_call_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeRun()
    monkeypatch.setattr(subprocess, "run", fake)
    policy, read_only = "policy", "read-only"
    monkeypatch.setenv("GH_TOKEN", read_only)
    before = dict(os.environ)
    oob.token_gh(policy)(oob.ACTIONS_POLICIES_GH_ARGS)
    oob.gh(oob.ACTIONS_POLICIES_GH_ARGS)
    given, plain = fake.envs
    assert given is not None
    assert given["GH_TOKEN"] == policy
    assert {k: v for k, v in given.items() if k != "GH_TOKEN"} == {
        k: v for k, v in before.items() if k != "GH_TOKEN"
    }
    assert plain is None
    assert dict(os.environ) == before
    assert os.environ["GH_TOKEN"] == read_only


# drift-policy-token design D3: a missing or empty policy token refuses before anything is read.


def hand_main(oob_dir: Path, monkeypatch: pytest.MonkeyPatch, calls: list[list[str]]) -> None:
    monkeypatch.setattr(oob, "OOB", oob_dir)
    monkeypatch.setattr(oob, "ROOT", oob_dir)
    monkeypatch.setattr(oob, "gh", fake_github(TYPES, PROJECTS, calls))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(oob_dir / "summary.md"))


def test_ci_without_the_policy_token_exits_2_before_reading_anything(
    oob_dir: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[list[str]] = []
    hand_main(oob_dir, monkeypatch, calls)
    assert oob.main(["--ci"]) == 2
    assert calls == []
    err = capsys.readouterr().err
    assert f"--ci needs {oob.POLICIES_TOKEN}" in err
    assert "Nothing was read" in err


@pytest.mark.parametrize("argv", [[], ["--ci"]], ids=["hand", "ci"])
@pytest.mark.parametrize("value", ["", "  "], ids=["empty", "blank"])
def test_an_empty_policy_token_exits_2_before_reading_anything(
    argv: list[str],
    value: str,
    oob_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[list[str]] = []
    hand_main(oob_dir, monkeypatch, calls)
    monkeypatch.setenv(oob.POLICIES_TOKEN, value)
    assert oob.main(argv) == 2
    assert calls == []
    assert f"{oob.POLICIES_TOKEN} is set but empty" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["--ci"]], ids=["hand", "ci"])
def test_a_set_policy_token_reads_the_policies_and_nothing_else(
    argv: list[str], oob_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main_calls: list[list[str]] = []
    policy_calls: list[list[str]] = []
    hand_main(oob_dir, monkeypatch, main_calls)
    asked = ci_token(monkeypatch, fake_github(TYPES, PROJECTS, policy_calls), token="t0ken")  # noqa: S106 (a stand-in)
    assert oob.main(argv) == 0
    assert asked == ["t0ken"]
    assert policy_calls
    assert all(is_policy_read(call) for call in policy_calls)
    assert not any(is_policy_read(call) for call in main_calls)


def test_a_hand_run_without_the_policy_token_reads_the_policies_with_gh_s_login(
    oob_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    hand_main(oob_dir, monkeypatch, calls)
    monkeypatch.setattr(oob, "token_gh", lambda token: pytest.fail(f"asked for {token!r}"))
    assert oob.main([]) == 0
    assert any(is_policy_read(call) for call in calls)
