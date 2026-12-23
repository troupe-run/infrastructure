"""Flags written before a gh subcommand are read as gh reads them (spec: guard-commands, "A gh
command is judged by the command gh runs" and "Only listed flags take a separate value before a gh
subcommand"; read-command-flag-values design D1-D3; #601)."""

from pathlib import Path

import pytest

import guard
import guard_gh

GH_RULES = ("owner-only", "gh-allow-list")


def refusal(command: str) -> guard.Decision | None:
    decisions = guard.shell_decisions(command, Path.cwd())
    return next((d for d in decisions if d.rule in GH_RULES), None)


def rule(command: str) -> str | None:
    found = refusal(command)
    return found.rule if found else None


# Flags before the subcommand (read-command-flag-values design D1-D3; #601): gh finds the group
# and subcommand stepping over -R and its value, and hands every other word to the subcommand.


@pytest.mark.parametrize(
    "command",
    [
        "gh -R troupe-run/troupe pr list",
        "gh --repo troupe-run/troupe pr list",
        "gh --repo=troupe-run/troupe pr list",
        "gh -Rtroupe-run/troupe pr list",
        "gh pr -R troupe-run/troupe list",
        "gh -R troupe-run/troupe pr -R troupe-run/troupe view 1",
    ],
)
def test_a_repository_before_the_subcommand_is_read_as_gh_reads_it(command: str) -> None:
    assert rule(command) is None


@pytest.mark.parametrize(
    "command", ["gh codespace -c name list", "gh codespace --repo-owner troupe-run -R x/y list"]
)
def test_codespace_s_own_flags_before_the_subcommand_are_stepped_over(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert "gh codespace list isn't on" in found.problem


def test_an_owner_only_act_with_the_repository_before_the_group_is_still_owner_only() -> None:
    assert rule("gh -R troupe-run/troupe pr merge 1") == "owner-only"


def test_a_throwaway_repository_before_the_group_is_exempt() -> None:
    assert rule("gh -R troupe-run/infra-probe-x pr merge 1") is None


@pytest.mark.parametrize(
    ("command", "group"),
    [
        ("gh --remove-label=hold issue edit 5 -R troupe-run/troupe", "hold"),
        ("gh --show-token=true auth status", "credentials"),
        ("gh --admin=true pr merge 1", "merge"),
    ],
)
def test_an_owner_only_flag_before_the_group_is_judged_as_if_after_it(
    command: str, group: str
) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "owner-only"
    assert found.problem == guard_gh.OWNER_ONLY_MESSAGES[group][0]


@pytest.mark.parametrize(
    ("command", "flag"),
    [
        ("gh -h github.com auth token", "-h"),
        ("gh --state open pr list", "--state"),
        ("gh --hostname github.com api user", "--hostname"),
        ("gh pr -h list", "-h"),
        ("gh pr --version list", "--version"),
        ("gh -- pr list", "--"),
        ("gh - pr list", "-"),
        ("gh -R troupe-run/troupe --state open pr list", "--state"),
        ("gh -c troupe-run/troupe repo create troupe-run/infra-probe-x", "-c"),
        ("gh --repo-owner troupe-run pr view 1", "--repo-owner"),
        ("gh -c 5 pr view", "-c"),
    ],
)
def test_a_flag_before_the_subcommand_that_isn_t_listed_is_refused(command: str, flag: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert f"`{flag}`" in found.problem
    assert f"Write `{flag}` after the subcommand" in found.fix


@pytest.mark.parametrize(
    "command",
    [
        "gh -h",
        "gh --help",
        "gh --version",
        "gh -R troupe-run/troupe",
        "gh --help auth token",
        "gh --state=open pr list",
    ],
)
def test_a_flag_with_no_subcommand_after_it_or_carrying_its_value_goes_ahead(command: str) -> None:
    assert rule(command) is None


@pytest.mark.parametrize(
    "command",
    [
        "gh --version pr merge 1",
        "gh pr --help merge 1",
        "gh -R --help pr merge 1",
    ],
)
def test_an_on_off_flag_or_a_help_value_before_the_subcommand_is_judged_with_it(
    command: str,
) -> None:
    assert rule(command) == "owner-only"


@pytest.mark.parametrize(
    "command",
    [
        "gh repo create -c troupe-run/infra-probe-x --public",
        "gh repo create troupe-run/infra-probe-x -c --public",
    ],
)
def test_a_subcommand_s_own_c_flag_after_it_is_still_on_off(command: str) -> None:
    # repo create's -c is --clone: codespace's -c takes a value only before the subcommand.
    assert rule(command) is None


def test_a_repository_before_gh_api_isn_t_read_as_its_endpoint() -> None:
    command = "gh -R troupe-run/infra-probe-x api -X DELETE repos/troupe-run/troupe"
    assert rule(command) == "owner-only"
