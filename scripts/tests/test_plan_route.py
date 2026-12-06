"""scripts/plan_route.py routes a pull request's plan: no plan, the member route with no approval,
or the owner's route (spec: ci-apply; plan-pr-members design D2, D3)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import SCRIPTS, git
from hypothesis import given
from hypothesis import strategies as st

import plan_needed
import plan_route

REPO_NAME = "troupe-run/infrastructure"
MEMBER = "plan-pr-member"
OWNER_ROUTE = "plan-pr"


def event(
    *,
    association: str = "MEMBER",
    head_repo: str = REPO_NAME,
    draft: bool = False,
    login: str = "martin-at-hpsgd",
) -> plan_route.Event:
    return plan_route.Event(
        association=association,
        head_repository=head_repo,
        repository=REPO_NAME,
        draft=draft,
        login=login,
    )


def added(path: str, *lines: str) -> str:
    """A `git diff -U0` that adds the lines to the path."""
    body = "".join(f"+{line}\n" for line in lines)
    head = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
    return f"{head}@@ -1,0 +1,{len(lines)} @@\n{body}"


def route(paths: list[str], diff: str = "", **kwargs: object) -> plan_route.Route:
    return plan_route.route(event(**kwargs), paths, diff)  # type: ignore[arg-type]


# A member's ordinary change to the declaration.


def test_a_member_s_change_to_the_declaration_takes_the_member_route() -> None:
    diff = added("tofu/labels.tf", 'resource "github_issue_label" "x" {', '  name = "x"', "}")
    result = route(["tofu/labels.tf", "tofu/labels/troupe.json", "docs/x.md"], diff)
    assert result == plan_route.Route(plan=True, environment=MEMBER, reasons=())


@pytest.mark.parametrize("association", ["OWNER", "MEMBER"])
def test_owner_and_member_are_members(association: str) -> None:
    assert route(["tofu/org.tf"], association=association).environment == MEMBER


# Who opened it.


@pytest.mark.parametrize(
    "association", ["CONTRIBUTOR", "COLLABORATOR", "FIRST_TIME_CONTRIBUTOR", "NONE", "member", ""]
)
def test_anyone_but_an_owner_or_member_waits_for_the_owner(association: str) -> None:
    result = route(["tofu/org.tf"], association=association)
    assert result.plan
    assert result.environment == OWNER_ROUTE
    assert any("isn't a member" in reason for reason in result.reasons)


@pytest.mark.parametrize("association", ["MEMBER", "OWNER", "NONE"])
def test_a_fork_isn_t_planned_whoever_opened_it(association: str) -> None:
    result = route(
        ["tofu/org.tf", "scripts/tofu.py"],
        head_repo="someone/infrastructure",
        association=association,
    )
    assert not result.plan
    assert result.reasons == ("a fork (`someone/infrastructure`): forks aren't planned",)


def test_a_head_repository_that_can_t_be_read_counts_as_a_fork() -> None:
    result = route(["tofu/org.tf"], head_repo="")
    assert not result.plan
    assert "fork" in result.reasons[0]


# What it changes: paths.


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/tofu-pr-plan.yml",
        ".github/dependabot.yml",
        "scripts/tofu.py",
        "scripts/tests/test_x.py",
        "tofu/.terraform.lock.hcl",
        "tofu/probe/.terraform.lock.hcl",
        "tofu/providers.tf",
        "tofu/versions.tf",
        "tofu/extra.tf.json",
        "tofu/extra.tofu.json",
    ],
)
def test_a_change_to_what_runs_with_the_credentials_waits_for_the_owner(path: str) -> None:
    result = route([path, "tofu/org.tf"])
    assert result.plan
    assert result.environment == OWNER_ROUTE
    assert any(path in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "path",
    ["tofu/scripts/x.tf", "docs/.github/x.md", "tofu/providers.tf.bak", "tofu/myproviders.tf"],
)
def test_a_path_is_matched_by_its_place_not_a_substring(path: str) -> None:
    result = route([path, "tofu/org.tf"])
    assert result.plan
    assert result.environment == MEMBER


# What it changes: added .tf lines.


@pytest.mark.parametrize(
    "line",
    [
        'data "external" "x" {',
        'data  "external"  "x" {',
        'data"external" "x" {',
        'provider "http" {',
        'provider"github" {',
        "  provider = github.other",
        "  required_providers {",
        '  source = "git::https://example.com/m.git"',
        '  source = "registry.example.com/x/y/z"',
        '  source = "hashicorp/http"',
        "  source = local.where",
        "  value = nonsensitive(var.x)",
        "  value = nonsensitive (var.x)",
        "  pem = var.github_app_pem",
        "  x = var.state_passphrase",
        "  x = var.cloudflare_api_token",
        "  email = var.billing_email",
        '  x = "${var.github_app_pem}"',
    ],
)
def test_an_added_tf_line_that_can_reach_a_credential_waits_for_the_owner(line: str) -> None:
    result = route(["tofu/x.tf"], added("tofu/x.tf", line))
    assert result.plan
    assert result.environment == OWNER_ROUTE
    assert any("tofu/x.tf" in reason for reason in result.reasons)


@pytest.mark.parametrize("suffix", [".tf", ".tofu"])
def test_both_configuration_suffixes_are_read(suffix: str) -> None:
    path = f"tofu/x{suffix}"
    assert route([path], added(path, 'data "external" "x" {')).environment == OWNER_ROUTE


@pytest.mark.parametrize(
    "line",
    [
        '  source = "./modules/repo"',
        '  source = "../shared"',
        '  name = "external"',
        '  description = "the provider of x"',
        "  # data external is not used here",
        "  value = sensitive(local.x)",
    ],
)
def test_an_ordinary_added_line_keeps_the_member_route(line: str) -> None:
    assert route(["tofu/x.tf"], added("tofu/x.tf", line)).environment == MEMBER


def test_a_removed_line_isn_t_judged() -> None:
    diff = (
        "diff --git a/tofu/x.tf b/tofu/x.tf\n--- a/tofu/x.tf\n+++ b/tofu/x.tf\n"
        "@@ -1 +0,0 @@\n-  x = var.github_app_pem\n"
    )
    assert route(["tofu/x.tf"], diff).environment == MEMBER


def test_lines_added_to_a_non_configuration_file_aren_t_judged() -> None:
    diff = added("docs/x.md", 'provider "http" {', "var.github_app_pem")
    assert route(["docs/x.md", "tofu/org.tf"], diff).environment == MEMBER


def test_the_credential_names_come_from_tofu_secrets() -> None:
    import tofu

    names = {name.removeprefix("TF_VAR_") for name in tofu.SECRETS}
    assert set(plan_route.CREDENTIAL_VARIABLES) == names
    assert "github_app_pem" in names


def test_every_reason_is_listed() -> None:
    diff = added("tofu/x.tf", 'provider "http" {')
    result = route(["scripts/tofu.py", "tofu/x.tf"], diff, association="NONE")
    assert result.environment == OWNER_ROUTE
    assert len(result.reasons) == 3


# Whether it plans at all.


def test_a_draft_isn_t_planned() -> None:
    result = route(["tofu/org.tf"], draft=True)
    assert not result.plan


def test_a_dependabot_pull_request_isn_t_planned_whatever_it_changes() -> None:
    assert not route(["scripts/tofu.py", "tofu/.terraform.lock.hcl"], login="dependabot[bot]").plan


def test_a_pull_request_of_only_never_read_files_isn_t_planned() -> None:
    assert not route(["docs/x.md", "openspec/changes/x/tasks.md"]).plan


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["docs/x.md"],
        ["docs/x.md", "tofu/org.tf"],
        ["uv.lock", "pyproject.toml"],
        ["tofu/.terraform.lock.hcl"],
        ["scripts/tests/test_x.py"],
        ["infra2/main.tf"],
        ["README.md", "CLAUDE.md", "oob/projects.json"],
    ],
)
def test_whether_it_plans_is_plan_needed_s_answer(paths: list[str]) -> None:
    assert route(paths).plan == plan_needed.plan_needed(paths)
    assert route(paths, association="NONE").plan == plan_needed.plan_needed(paths)


# The command line, against a real merge commit.


def repo_with_merge(tmp_path: Path, files: dict[str, str | None]) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "tofu").mkdir()
    (repo / "tofu" / "org.tf").write_text('resource "x" "y" {}\n', encoding="utf-8")
    (repo / "tofu" / "providers.tf").write_text('provider "github" {}\n', encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "base")
    git(repo, "checkout", "-q", "-b", "pr")
    for name, text in files.items():
        path = repo / name
        if text is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "change")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    sha = git(repo, "rev-parse", "HEAD").stdout.strip()
    return repo, sha


def write_event(tmp_path: Path, association: str = "MEMBER", head: str = REPO_NAME) -> Path:
    path = tmp_path / "event.json"
    path.write_text(
        json.dumps(
            {
                "pull_request": {
                    "draft": False,
                    "author_association": association,
                    "user": {"login": "martin-at-hpsgd"},
                    "head": {"repo": {"full_name": head}},
                }
            }
        ),
        encoding="utf-8",
    )
    return path


def run_cli(
    repo: Path, sha: str, event_path: Path, summary: Path
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "plan_route.py"),
            "--event",
            str(event_path),
            "--repository",
            REPO_NAME,
            "--merge",
            sha,
            "--summary",
            str(summary),
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def outputs(stdout: str) -> dict[str, str]:
    return dict(line.split("=", 1) for line in stdout.splitlines() if "=" in line)


def test_the_script_routes_a_merge_commit_and_prints_github_outputs(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/org.tf": 'resource "x" "z" {}\n'})
    summary = tmp_path / "summary.md"
    result = run_cli(repo, sha, write_event(tmp_path), summary)
    assert result.returncode == 0, result.stderr
    assert outputs(result.stdout) == {
        "plan": "true",
        "environment": MEMBER,
        "sha": sha,
        "reasons": "",
    }
    assert "member route" in summary.read_text(encoding="utf-8")


def test_the_script_sees_a_deleted_provider_file(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/providers.tf": None})
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert result.returncode == 0, result.stderr
    assert outputs(result.stdout)["environment"] == OWNER_ROUTE


def test_the_script_sees_a_provider_file_renamed_away(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(
        tmp_path,
        {"tofu/providers.tf": None, "tofu/other.tf": 'provider "github" {}\n'},
    )
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert outputs(result.stdout)["environment"] == OWNER_ROUTE
    assert "tofu/providers.tf" in outputs(result.stdout)["reasons"]


def test_the_script_names_reasons_in_its_output_and_summary(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/x.tf": 'data "external" "x" {}\n'})
    summary = tmp_path / "summary.md"
    result = run_cli(repo, sha, write_event(tmp_path, association="CONTRIBUTOR"), summary)
    found = outputs(result.stdout)
    assert found["environment"] == OWNER_ROUTE
    assert "isn't a member" in found["reasons"]
    assert "tofu/x.tf" in found["reasons"]
    text = summary.read_text(encoding="utf-8")
    assert "owner's approval" in text
    assert "tofu/x.tf" in text


def test_a_fork_s_summary_says_forks_aren_t_planned(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/org.tf": 'resource "x" "z" {}\n'})
    summary = tmp_path / "summary.md"
    result = run_cli(repo, sha, write_event(tmp_path, head="someone/infrastructure"), summary)
    assert outputs(result.stdout)["plan"] == "false"
    assert "forks aren't planned" in summary.read_text(encoding="utf-8")


def test_a_merge_commit_that_can_t_be_read_fails(tmp_path: Path) -> None:
    repo, _ = repo_with_merge(tmp_path, {"tofu/org.tf": "x\n"})
    result = run_cli(repo, "0" * 40, write_event(tmp_path), tmp_path / "s.md")
    assert result.returncode != 0
    assert "environment=" not in result.stdout


def test_an_event_that_can_t_be_read_fails(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/org.tf": "x\n"})
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    result = run_cli(repo, sha, bad, tmp_path / "s.md")
    assert result.returncode != 0
    assert "environment=" not in result.stdout


# Property tests: across generated pull requests, whether it plans is plan_needed's answer for
# anything but a draft, Dependabot's or a fork; the member route needs every condition; and adding
# a protected path or a credential-reaching line never makes a pull request's route less strict.

SEGMENTS = st.sampled_from(
    [
        "tofu",
        "docs",
        "openspec",
        "scripts",
        "tests",
        ".github",
        "workflows",
        "oob",
        "org-profile",
        "x",
        "labels",
    ]
)
NAMES = st.sampled_from(
    [
        "org.tf",
        "x.tf",
        "x.tofu",
        "providers.tf",
        "versions.tf",
        ".terraform.lock.hcl",
        "x.tf.json",
        "README.md",
        "CLAUDE.md",
        "pyproject.toml",
        "uv.lock",
        "x.json",
        "x.py",
        "x.md",
    ]
)
PATHS = st.lists(
    st.builds(lambda dirs, name: "/".join([*dirs, name]), st.lists(SEGMENTS, max_size=3), NAMES),
    max_size=6,
)
ASSOCIATIONS = st.sampled_from(["OWNER", "MEMBER", "CONTRIBUTOR", "COLLABORATOR", "NONE"])


@given(paths=PATHS, association=ASSOCIATIONS)
def test_whether_a_same_repository_pull_request_plans_is_plan_needed_s_answer(
    paths: list[str], association: str
) -> None:
    assert route(paths, association=association).plan == plan_needed.plan_needed(paths)


@given(paths=PATHS, association=ASSOCIATIONS)
def test_the_member_route_needs_a_member_and_no_protected_path(
    paths: list[str], association: str
) -> None:
    result = route(paths, association=association)
    if result.plan and result.environment == MEMBER:
        assert association in {"OWNER", "MEMBER"}
        assert not any(plan_route.protected_path(path) for path in paths)
        assert result.reasons == ()
    if result.plan and result.environment == OWNER_ROUTE:
        assert result.reasons


@given(paths=PATHS, extra=st.sampled_from(["scripts/x.py", ".github/x.yml", "tofu/versions.tf"]))
def test_adding_a_protected_path_never_takes_the_member_route(paths: list[str], extra: str) -> None:
    result = route([*paths, extra])
    assert result.plan
    assert result.environment == OWNER_ROUTE
