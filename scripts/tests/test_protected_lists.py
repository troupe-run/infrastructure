"""The lists that name the protected repositories, and that nothing else holds to
tofu/repositories.tf: the board's links, the table of Apps, the required checks and the merge queue
(specs: rulesets, repositories, teams-and-access; protect-workspace-repo design D3).

The milestones, the other out-of-band records and the App-token steps are held to it by
test_milestones.py, test_oob_managed.py and test_oob_job.py, and the contributing guide's table to
tofu/required-checks.json by test_org_profile.py. The table of Apps is written by hand: these check
what it says, not where an App is installed, which no token here can read.
"""

import json
import re
from typing import Any

import pytest

import oob
import tofu_text

pytestmark = [pytest.mark.oob, pytest.mark.tofu]

BOARD = "troupe roadmap"
PROJECTS = "oob/projects.json"
APPS = "oob/README.md"
CHECKS = "tofu/required-checks.json"
DECLARATIONS = "tofu/repositories.tf"

type Checks = dict[str, list[dict[str, str]]]


def repositories_tf() -> str:
    return tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")


def required_checks() -> Checks:
    checks: Checks = json.loads((tofu_text.REPO / CHECKS).read_text(encoding="utf-8"))
    return checks


def missing(expected: set[str], listed: set[str], where: str) -> list[str]:
    return [f"{repository}: not in {where}" for repository in sorted(expected - listed)]


def extra(expected: set[str], listed: set[str], where: str) -> list[str]:
    return [f"{repository}: shouldn't be in {where}" for repository in sorted(listed - expected)]


def board_problems(projects: list[dict[str, Any]], text: str) -> list[str]:
    """The board is linked to exactly the protected repositories with projects on."""
    [board] = [project for project in projects if project["title"] == BOARD]
    settings = tofu_text.module_settings(text)
    expected = {
        name
        for name in tofu_text.protected_repositories(text)
        if settings[name].get("has_projects") == "true"
    }
    listed = set(board["repositories"])
    return missing(expected, listed, PROJECTS) + extra(expected, listed, PROJECTS)


def app_repositories(readme: str, app: str) -> set[str]:
    """The repositories the table of Apps gives an App."""
    rows = re.findall(rf"^\| `{re.escape(app)}` \| ([^|]*) \|", readme, re.M)
    assert len(rows) == 1, f"{APPS} has {len(rows)} rows for {app}, not one"
    return set(re.findall(r"`([^`]+)`", rows[0]))


def app_problems(readme: str, text: str, checks: Checks) -> list[str]:
    """The infrastructure App is on exactly the protected repositories, and the DCO App on at least
    each one that requires its check: it's on .github too, which doesn't."""
    protected = tofu_text.protected_repositories(text)
    infrastructure = app_repositories(readme, "troupe-run-infrastructure")
    where = f"troupe-run-infrastructure's row in {APPS}"
    dco = {name for name, required in checks.items() if any(c["app"] == "dco" for c in required)}
    return (
        missing(protected, infrastructure, where)
        + extra(protected, infrastructure, where)
        + missing(dco, app_repositories(readme, "dco"), f"dco's row in {APPS}")
    )


def pull_request_problems(text: str, checks: Checks) -> list[str]:
    """Each repository that takes pull requests declares its checks, uses them, and has its queue
    on, and no other repository declares any."""
    expected = tofu_text.pull_request_repositories(text)
    declared = {name for name, required in checks.items() if required}
    problems = missing(expected, declared, CHECKS) + extra(expected, set(checks), CHECKS)
    for name, settings in sorted(tofu_text.module_settings(text).items()):
        if name not in expected:
            continue
        if settings.get("required_checks") != f'local.checks_for["{name}"]':
            problems.append(f'{name}: doesn\'t use local.checks_for["{name}"] in {DECLARATIONS}')
        if settings.get("merge_queue") != "true":
            problems.append(f"{name}: its merge queue isn't on in {DECLARATIONS}")
    return problems


def test_the_board_is_linked_to_exactly_the_protected_repositories_with_projects_on() -> None:
    projects = json.loads((oob.OOB / "projects.json").read_text(encoding="utf-8"))
    assert board_problems(projects, repositories_tf()) == []


def test_the_table_of_apps_names_the_repositories_that_need_each() -> None:
    readme = (oob.OOB / "README.md").read_text(encoding="utf-8")
    assert app_problems(readme, repositories_tf(), required_checks()) == []


def test_each_repository_that_takes_pull_requests_declares_its_checks_and_its_queue() -> None:
    assert pull_request_problems(repositories_tf(), required_checks()) == []


def module(name: str, *settings: str) -> str:
    lines = "".join(f"  {setting}\n" for setting in settings)
    return f'module "repo_{name}" {{\n  name = "{name}"\n{lines}}}\n'


def governed(name: str) -> str:
    """A repository that takes pull requests, with nothing missing."""
    return module(
        name,
        "has_projects = true",
        f'required_checks = local.checks_for["{name}"]',
        "merge_queue = true",
    )


APP_ONLY = module("profile", 'main_ruleset = "app-only"')
UNPROTECTED = module("new", 'main_ruleset = "none"', "has_projects = true")
TEXT = governed("a") + governed("b") + APP_ONLY + UNPROTECTED
DCO = {"context": "DCO", "app": "dco"}
CI = {"context": "check", "app": "github-actions"}


def board(*linked: str) -> list[dict[str, Any]]:
    return [{"title": BOARD, "repositories": list(linked)}, {"title": "other", "repositories": []}]


def apps(infrastructure: str, dco: str) -> str:
    return (
        "| App | Repositories | Confirmed |\n|---|---|---|\n"
        f"| `troupe-run-infrastructure` | {infrastructure} | `b` later, owner |\n"
        f"| `dco` | {dco} | owner |\n"
    )


def test_sound_lists_have_no_problems() -> None:
    checks = {"a": [DCO], "b": [CI]}
    assert board_problems(board("a", "b"), TEXT) == []
    assert app_problems(apps("`a`, `b`, `profile`", "`a`, `profile`"), TEXT, checks) == []
    assert pull_request_problems(TEXT, checks) == []


def test_a_protected_repository_the_board_leaves_out_is_named() -> None:
    assert board_problems(board("a"), TEXT) == ["b: not in oob/projects.json"]


@pytest.mark.parametrize("name", ["profile", "new"])
def test_a_repository_with_projects_off_or_no_ruleset_is_named_on_the_board(name: str) -> None:
    assert board_problems(board("a", "b", name), TEXT) == [
        f"{name}: shouldn't be in oob/projects.json"
    ]


def test_a_protected_repository_the_infrastructure_apps_row_leaves_out_is_named() -> None:
    """`b` is named in the row's last column, which isn't its list."""
    assert app_problems(apps("`a`, `profile`", "none"), TEXT, {}) == [
        "b: not in troupe-run-infrastructure's row in oob/README.md"
    ]


def test_an_unprotected_repository_in_the_infrastructure_apps_row_is_named() -> None:
    assert app_problems(apps("`a`, `b`, `new`, `profile`", "none"), TEXT, {}) == [
        "new: shouldn't be in troupe-run-infrastructure's row in oob/README.md"
    ]


def test_a_repository_that_requires_dco_and_isnt_in_its_row_is_named() -> None:
    checks = {"a": [DCO], "b": [CI, DCO]}
    assert app_problems(apps("`a`, `b`, `profile`", "`a`"), TEXT, checks) == [
        "b: not in dco's row in oob/README.md"
    ]


def test_an_app_with_no_row_is_an_error_not_an_empty_list() -> None:
    with pytest.raises(AssertionError, match="0 rows for dco"):
        app_repositories("| App | Repositories | Confirmed |\n", "dco")


@pytest.mark.parametrize("checks", [{"a": [DCO]}, {"a": [DCO], "b": []}])
def test_a_repository_with_no_required_checks_is_named(checks: Checks) -> None:
    assert pull_request_problems(TEXT, checks) == ["b: not in tofu/required-checks.json"]


@pytest.mark.parametrize("name", ["profile", "new", "gone"])
def test_checks_for_a_repository_that_takes_no_pull_requests_are_named(name: str) -> None:
    checks = {"a": [DCO], "b": [CI], name: [DCO]}
    assert pull_request_problems(TEXT, checks) == [
        f"{name}: shouldn't be in tofu/required-checks.json"
    ]


@pytest.mark.parametrize(
    "written", ["", '  required_checks = local.checks_for["a"]\n', "  required_checks = []\n"]
)
def test_a_module_that_doesnt_use_its_own_checks_is_named(written: str) -> None:
    text = TEXT.replace('  required_checks = local.checks_for["b"]\n', written)
    assert pull_request_problems(text, {"a": [DCO], "b": [CI]}) == [
        'b: doesn\'t use local.checks_for["b"] in tofu/repositories.tf'
    ]


@pytest.mark.parametrize("written", ["", "  merge_queue = false\n"])
def test_a_repository_that_takes_pull_requests_with_its_queue_off_is_named(written: str) -> None:
    text = governed("a") + governed("b").replace("  merge_queue = true\n", written)
    assert pull_request_problems(text, {"a": [DCO], "b": [CI]}) == [
        "b: its merge queue isn't on in tofu/repositories.tf"
    ]
