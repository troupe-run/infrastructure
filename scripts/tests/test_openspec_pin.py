"""The weekly check compares guard.yml's OpenSpec pin with npm's latest release, and keeps one
"OpenSpec pin is behind" issue while it's behind (spec: dependency-updates; openspec-2-4-1 design
D1, D5).

npm's and GitHub's answers are the real payloads in fixtures/openspec-pin (its README says where
each came from). A test that needs another value changes that one field, so every shape is the
service's.
"""

import copy
import json
import re
import urllib.error
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO

import openspec_pin as op

FIXTURES = Path(__file__).parent / "fixtures" / "openspec-pin"
REPOSITORY = "troupe-run/infrastructure"
ISSUE_URL = "https://github.com/troupe-run/infrastructure/issues/900"


def registry(**fields: Any) -> bytes:  # noqa: ANN401
    loaded = json.loads((FIXTURES / "registry-latest.json").read_text(encoding="utf-8"))
    loaded.update(fields)
    return json.dumps(loaded).encode()


def issues_page() -> list[dict[str, Any]]:
    loaded = json.loads((FIXTURES / "issues.json").read_text(encoding="utf-8"))
    assert isinstance(loaded, list)
    return loaded


def tracking_issue(number: int = 900, body: str = "old body") -> dict[str, Any]:
    """Issue 338 of the fixture, opened by the workflow's token, as the tracking issue."""
    issue = copy.deepcopy(next(i for i in issues_page() if i["number"] == 338))
    issue.update(
        number=number, title=op.TITLE, state="open", body=body, labels=[{"name": "dependencies"}]
    )
    issue["html_url"] = f"https://github.com/troupe-run/infrastructure/issues/{number}"
    return issue


def guard_yml(*pin_lines: str) -> str:
    return (
        "jobs:\n  guard:\n    env:\n"
        + "".join(f"{line}\n" for line in pin_lines)
        + "    steps: []\n"
    )


# The pin (design D5)


@pytest.mark.parametrize(
    "line",
    [
        "      OPENSPEC_VERSION: 2.4.1",
        '      OPENSPEC_VERSION: "2.4.1"',
        "      OPENSPEC_VERSION: '2.4.1'",
        "      OPENSPEC_VERSION: 2.4.1 # moved by pull request",
    ],
)
def test_the_pin_is_read_plain_quoted_or_commented(line: str) -> None:
    assert op.read_pin(guard_yml(line)) == "2.4.1"


@pytest.mark.parametrize(
    ("lines", "says"),
    [
        ((), "sets it 0 times (none)"),
        (
            ("      OPENSPEC_VERSION: 2.4.1", "      OPENSPEC_VERSION: 2.5.0"),
            "sets it 2 times ('2.4.1', '2.5.0')",
        ),
        (("      OPENSPEC_VERSION: ^2.4.1",), "'^2.4.1', which isn't an exact version"),
        (("      OPENSPEC_VERSION: latest",), "'latest', which isn't an exact version"),
        (("      OPENSPEC_VERSION: 2.5.0-beta.1",), "'2.5.0-beta.1', which isn't an exact version"),
        (("      OPENSPEC_VERSION:",), "'', which isn't an exact version"),
    ],
)
def test_a_pin_that_isnt_one_exact_version_is_refused_naming_the_file(
    lines: tuple[str, ...], says: str
) -> None:
    with pytest.raises(op.ReadError) as refused:
        op.read_pin(guard_yml(*lines))
    assert ".github/workflows/guard.yml" in str(refused.value)
    assert says in str(refused.value)


def test_the_real_pin_is_read_from_this_repositorys_guard_yml() -> None:
    text = (REPO / op.PIN_PATH).read_text(encoding="utf-8")
    written = re.search(r"^\s*OPENSPEC_VERSION:\s*(\S+)\s*$", text, re.M)
    assert written is not None
    assert op.read_pin(text) == written.group(1)
    assert op.EXACT_VERSION.fullmatch(written.group(1))


# npm's latest release (design D5)


def test_the_registrys_latest_version_is_read() -> None:
    assert op.parse_latest(registry()) == "2.4.1"


def test_the_latest_version_is_fetched_from_the_registry_url() -> None:
    asked: list[str] = []

    def fetch(url: str) -> bytes:
        asked.append(url)
        return registry(version="2.5.0")

    assert op.fetch_latest(fetch) == "2.5.0"
    assert asked == ["https://registry.npmjs.org/@fission-ai%2Fopenspec/latest"]


@pytest.mark.parametrize(
    ("payload", "says"),
    [
        (b"<html>not json</html>", "isn't JSON"),
        (b"[]", "isn't a JSON object"),
        (registry(name="@fission-ai/other"), "names '@fission-ai/other'"),
        (registry(version="2.5.0-beta.1"), "'2.5.0-beta.1', which isn't an exact version"),
        (registry(version=250), "250, which isn't an exact version"),
    ],
)
def test_an_answer_that_isnt_one_exact_version_of_the_package_is_refused(
    payload: bytes, says: str
) -> None:
    with pytest.raises(op.ReadError) as refused:
        op.parse_latest(payload)
    assert op.REGISTRY_URL in str(refused.value)
    assert says in str(refused.value)


@pytest.mark.parametrize(
    "error",
    [
        urllib.error.URLError("no route to host"),
        urllib.error.HTTPError(op.REGISTRY_URL, 503, "Service Unavailable", None, None),  # type: ignore[arg-type]
        TimeoutError("timed out"),
    ],
)
def test_a_registry_that_cant_be_reached_is_named_with_the_error(error: Exception) -> None:
    def fetch(url: str) -> bytes:
        raise error

    with pytest.raises(op.ReadError) as refused:
        op.fetch_latest(fetch)
    assert op.REGISTRY_URL in str(refused.value)
    assert str(error) in str(refused.value)


@pytest.mark.parametrize(
    ("pin", "latest", "behind"),
    [
        ("2.4.1", "2.4.1", False),
        ("2.4.1", "2.5.0", True),
        ("2.4.1", "2.4.2", True),
        ("2.4.1", "3.0.0", True),
        ("2.5.0", "2.4.1", False),
        ("2.9.0", "2.10.0", True),
        ("2.10.0", "2.9.0", False),
    ],
)
def test_behind_compares_versions_as_numbers(pin: str, latest: str, behind: bool) -> None:
    assert op.is_behind(pin, latest) is behind


# The issue's body


def test_the_body_names_both_versions_the_releases_and_the_procedure() -> None:
    body = op.issue_body("2.4.1", "2.5.0")
    assert "**2.4.1**" in body
    assert "**2.5.0**" in body
    assert "https://github.com/Fission-AI/OpenSpec/releases" in body
    assert "Moving the OpenSpec version" in body
    assert "docs/tool-versions.md#moving-the-openspec-version" in body
    assert ".github/workflows/openspec-pin.yml" in body


def test_the_body_says_to_work_out_each_repositorys_update_diff_before_moving_the_pin() -> None:
    body = op.issue_body("2.4.1", "2.5.0")
    update = body.index(
        "run `openspec update` and `openspec init --scope project --tools claude` at 2.5.0"
    )
    diff = body.index("read the whole diff first")
    validate = body.index("Run `openspec validate --all --strict` at 2.5.0")
    pin = body.index(
        "Move the pin to 2.5.0 by pull request here, with this repository's skills regenerated"
    )
    others = body.index("small pull request in each repository for anything step 1's diff changes")
    assert update < diff < validate < pin < others


# Keeping the issue


class FakeIssues:
    def __init__(self, open_issue: op.Issue | None = None) -> None:
        self.open_issue = open_issue
        self.calls: list[tuple[Any, ...]] = []

    def find_open(self) -> op.Issue | None:
        return self.open_issue

    def create(self, body: str) -> str:
        self.calls.append(("create", body))
        return ISSUE_URL

    def edit(self, number: int, body: str) -> None:
        self.calls.append(("edit", number, body))

    def close(self, number: int, comment: str) -> None:
        self.calls.append(("close", number, comment))


def test_a_pin_behind_with_no_issue_open_opens_one() -> None:
    issues = FakeIssues()
    outcome = op.upkeep("2.4.1", "2.5.0", issues)
    assert issues.calls == [("create", op.issue_body("2.4.1", "2.5.0"))]
    assert outcome == op.Outcome("opened", ISSUE_URL)


def test_a_new_release_while_the_issue_is_open_replaces_its_body() -> None:
    issues = FakeIssues(op.Issue(900, op.issue_body("2.4.1", "2.5.0")))
    outcome = op.upkeep("2.4.1", "2.6.0", issues)
    assert issues.calls == [("edit", 900, op.issue_body("2.4.1", "2.6.0"))]
    assert outcome == op.Outcome("updated", None)


def test_a_moved_pin_still_behind_replaces_the_body() -> None:
    issues = FakeIssues(op.Issue(900, op.issue_body("2.4.1", "2.6.0")))
    op.upkeep("2.5.0", "2.6.0", issues)
    assert issues.calls == [("edit", 900, op.issue_body("2.5.0", "2.6.0"))]


def test_an_issue_that_already_says_it_is_left_alone() -> None:
    issues = FakeIssues(op.Issue(900, op.issue_body("2.4.1", "2.5.0")))
    outcome = op.upkeep("2.4.1", "2.5.0", issues)
    assert issues.calls == []
    assert outcome == op.Outcome("unchanged", None)


@pytest.mark.parametrize("pin", ["2.5.0", "2.6.0"])
def test_a_pin_caught_up_closes_the_issue_naming_the_version(pin: str) -> None:
    issues = FakeIssues(op.Issue(900, op.issue_body("2.4.1", "2.5.0")))
    outcome = op.upkeep(pin, "2.5.0", issues)
    assert len(issues.calls) == 1
    action, number, comment = issues.calls[0]
    assert (action, number) == ("close", 900)
    assert pin in comment
    assert outcome == op.Outcome("closed", None)


def test_a_current_pin_with_no_issue_does_nothing() -> None:
    issues = FakeIssues()
    assert op.upkeep("2.4.1", "2.4.1", issues) == op.Outcome("none", None)
    assert issues.calls == []


# GitHub, through gh


class FakeGh:
    """Answers `gh api` with pages of issues, and records every other command with its input."""

    def __init__(self, pages: list[list[dict[str, Any]]], code: int = 0) -> None:
        self.pages = pages
        self.code = code
        self.calls: list[tuple[list[str], str | None]] = []

    def __call__(self, args: list[str], stdin: str | None = None) -> op.GhResult:
        self.calls.append((args, stdin))
        if self.code != 0:
            return op.GhResult(self.code, "", "HTTP 502: Bad Gateway")
        if args[:1] == ["api"]:
            return op.GhResult(0, json.dumps(self.pages), "")
        if args[:2] == ["issue", "create"]:
            return op.GhResult(0, ISSUE_URL + "\n", "")
        return op.GhResult(0, "", "")


def test_the_open_issue_is_found_through_the_rest_list_by_title_label_and_author() -> None:
    page = issues_page()
    gh = FakeGh([[*page, tracking_issue(902, "b"), tracking_issue(901, "a")]])
    found = op.GhIssues(gh, REPOSITORY).find_open()
    assert found == op.Issue(901, "a")
    ((args, _),) = gh.calls
    assert args == [
        "api", "--paginate", "--slurp",
        "repos/troupe-run/infrastructure/issues?state=open&labels=dependencies&per_page=100",
    ]  # fmt: skip


@pytest.mark.parametrize(
    "change",
    [
        {"title": "Dependency advisories"},
        {"user": {"login": "martin-at-hpsgd"}},
        {
            "pull_request": {
                "url": "https://api.github.com/repos/troupe-run/infrastructure/pulls/900"
            }
        },
    ],
)
def test_an_issue_not_opened_by_the_check_isnt_taken_for_it(change: dict[str, Any]) -> None:
    issue = tracking_issue()
    issue.update(change)
    assert op.GhIssues(FakeGh([[*issues_page(), issue]]), REPOSITORY).find_open() is None


def test_a_null_body_reads_as_empty() -> None:
    issue = tracking_issue()
    issue["body"] = None
    assert op.GhIssues(FakeGh([[issue]]), REPOSITORY).find_open() == op.Issue(900, "")


@pytest.mark.parametrize("stdout", ["not json", "{}", "[{}]", '[[{"number": "x"}]]'])
def test_an_issue_list_that_cant_be_read_is_refused(stdout: str) -> None:
    def gh(args: list[str], stdin: str | None = None) -> op.GhResult:
        return op.GhResult(0, stdout, "")

    with pytest.raises(op.ReadError, match="issues"):
        op.GhIssues(gh, REPOSITORY).find_open()


def test_a_failed_gh_command_is_refused_with_its_error() -> None:
    with pytest.raises(op.ReadError, match="HTTP 502"):
        op.GhIssues(FakeGh([], code=1), REPOSITORY).find_open()
    with pytest.raises(op.ReadError, match="HTTP 502"):
        op.GhIssues(FakeGh([], code=1), REPOSITORY).create("body")


def test_the_issue_is_opened_edited_and_closed_with_gh() -> None:
    gh = FakeGh([])
    issues = op.GhIssues(gh, REPOSITORY)
    assert issues.create("the body") == ISSUE_URL
    issues.edit(900, "new body")
    issues.close(900, "caught up")
    assert gh.calls == [
        (["issue", "create", "-R", REPOSITORY, "--title", op.TITLE, "--label", "dependencies",
          "--body-file", "-"], "the body"),
        (["issue", "edit", "900", "-R", REPOSITORY, "--body-file", "-"], "new body"),
        (["issue", "close", "900", "-R", REPOSITORY, "--comment", "caught up"], None),
    ]  # fmt: skip


def test_a_created_issue_whose_url_isnt_an_issue_here_is_refused() -> None:
    def gh(args: list[str], stdin: str | None = None) -> op.GhResult:
        return op.GhResult(0, "https://github.com/troupe-run/other/issues/1\n", "")

    with pytest.raises(op.ReadError, match="isn't an issue in troupe-run/infrastructure"):
        op.GhIssues(gh, REPOSITORY).create("body")


# The command


def run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    *,
    pin: str = "      OPENSPEC_VERSION: 2.4.1",
    latest: bytes | Exception = b"",
    pages: list[list[dict[str, Any]]] | None = None,
    actions: bool = True,
) -> tuple[int, str, FakeGh, Path]:
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / op.PIN_PATH).write_text(guard_yml(pin), encoding="utf-8")
    output = tmp_path / "github-output"
    output.write_text("", encoding="utf-8")
    gh = FakeGh(pages if pages is not None else [issues_page()])

    def fetch(url: str) -> bytes:
        if isinstance(latest, Exception):
            raise latest
        return latest or registry()

    env = {"GITHUB_ACTIONS": "true"} if actions else {}
    code = op.main(
        ["--repository", REPOSITORY, "--github-output", str(output)],
        env=env, fetch=fetch, gh=gh, root=tmp_path,
    )  # fmt: skip
    return code, capsys.readouterr().out, gh, output


def writes(gh: FakeGh) -> list[list[str]]:
    return [args for args, _ in gh.calls if args[:1] != ["api"]]


def test_a_pin_behind_opens_the_issue_and_hands_its_url_to_the_board_job(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, gh, output = run(tmp_path, capsys, latest=registry(version="2.5.0"))
    assert code == 0
    assert [args[:2] for args in writes(gh)] == [["issue", "create"]]
    assert output.read_text(encoding="utf-8") == f"issue-url={ISSUE_URL}\n"
    assert "2.4.1" in out
    assert "2.5.0" in out
    assert "opened" in out


def test_a_current_pin_touches_nothing_and_hands_over_no_url(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, gh, output = run(tmp_path, capsys)
    assert code == 0
    assert writes(gh) == []
    assert output.read_text(encoding="utf-8") == ""
    assert "current" in out


def test_an_edit_or_close_hands_over_no_url(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, gh, output = run(tmp_path, capsys, pages=[[tracking_issue()]])
    assert code == 0
    assert [args[:2] for args in writes(gh)] == [["issue", "close"]]
    assert output.read_text(encoding="utf-8") == ""


def test_a_registry_that_cant_be_reached_fails_the_run_touching_no_issue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, gh, _ = run(tmp_path, capsys, latest=urllib.error.URLError("no route to host"))
    assert code == 2
    assert gh.calls == []
    assert op.REGISTRY_URL in out
    assert "no route to host" in out


def test_a_pin_that_is_a_range_fails_the_run_touching_no_issue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, gh, _ = run(tmp_path, capsys, pin="      OPENSPEC_VERSION: ^2.4.1")
    assert code == 2
    assert gh.calls == []
    assert ".github/workflows/guard.yml" in out
    assert "'^2.4.1'" in out


def test_a_missing_guard_yml_fails_the_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = op.main(
        ["--repository", REPOSITORY],
        env={},
        fetch=lambda url: registry(),
        gh=FakeGh([]),
        root=tmp_path,
    )
    assert code == 2
    assert ".github/workflows/guard.yml" in capsys.readouterr().out


def test_run_outside_actions_reads_and_only_says_what_it_would_do(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, gh, output = run(tmp_path, capsys, latest=registry(version="2.5.0"), actions=False)
    assert code == 0
    assert writes(gh) == []
    assert [args[:1] for args, _ in gh.calls] == [["api"]]
    assert "would open" in out
    assert output.read_text(encoding="utf-8") == ""


@pytest.mark.parametrize(
    ("pages", "latest", "says"),
    [
        (
            [[tracking_issue(body="old")]],
            registry(version="2.5.0"),
            "would replace the body of #900",
        ),
        ([[tracking_issue(body="old")]], registry(), "would close #900"),
    ],
)
def test_run_outside_actions_names_the_edit_or_close_it_would_make(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    pages: list[list[dict[str, Any]]],
    latest: bytes,
    says: str,
) -> None:
    code, out, gh, _ = run(tmp_path, capsys, pages=pages, latest=latest, actions=False)
    assert code == 0
    assert writes(gh) == []
    assert says in out
