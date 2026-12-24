"""scripts/plan_route.py routes a pull request's plan: no plan, the member route with no approval,
or the owner's route (spec: pr-plan-routes; plan-pr-members design D2, D3)."""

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


def route(paths: list[str], symlinks: tuple[str, ...] = (), **kwargs: object) -> plan_route.Route:
    return plan_route.route(event(**kwargs), paths, symlinks)  # type: ignore[arg-type]


# A member's change to data files.


def test_a_member_s_change_to_data_files_takes_the_member_route() -> None:
    result = route(["tofu/labels/troupe.json", "tofu/milestones.json", "docs/x.md"])
    assert result == plan_route.Route(plan=True, environment=MEMBER, reasons=())


@pytest.mark.parametrize("association", ["OWNER", "MEMBER"])
def test_owner_and_member_are_members(association: str) -> None:
    assert route(["tofu/dns.json"], association=association).environment == MEMBER


@pytest.mark.parametrize(
    "path",
    [
        "tofu/dns.json",
        "tofu/required-checks.json",
        "tofu/labels/workflow.json",
        "tofu/dependabot/troupe.yml",
        "tofu/modules/repository/x.json",
    ],
)
def test_each_data_file_under_tofu_takes_the_member_route(path: str) -> None:
    assert route([path]).environment == MEMBER


# Who opened it.


@pytest.mark.parametrize(
    "association", ["CONTRIBUTOR", "COLLABORATOR", "FIRST_TIME_CONTRIBUTOR", "NONE", "member", ""]
)
def test_anyone_but_an_owner_or_member_waits_for_the_owner(association: str) -> None:
    result = route(["tofu/dns.json"], association=association)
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
    result = route(["tofu/dns.json"], head_repo="")
    assert not result.plan
    assert "fork" in result.reasons[0]


# What it changes: anything OpenTofu reads that isn't a data file under tofu/ waits for the owner.


@pytest.mark.parametrize(
    "path",
    [
        # Any OpenTofu code: `file("/proc/self/environ")` reads the credentials (design D3).
        "tofu/org.tf",
        "tofu/x.tofu",
        "tofu/modules/repository/main.tf",
        "tofu/override.tf",
        "tofu/x_override.tf",
        "tofu/providers.tf",
        "tofu/versions.tf",
        "tofu/extra.tf.json",
        "tofu/extra.tofu.json",
        "tofu/terraform.tfvars.json",
        "tofu/x.auto.tfvars.json",
        "tofu/x.tfvars",
        "tofu/.terraform.lock.hcl",
        "tofu/secrets.env",
        "tofu/dependabot/x.yaml",
        "tofu/.terraform/modules/modules.json",
        "tofu/labels/.x.json",
        # What runs with the credentials, and what OpenTofu delivers.
        ".github/workflows/tofu-pr-plan.yml",
        ".github/x.json",
        "scripts/tofu.py",
        "scripts/mutation.json",
        "org-profile/README.md",
        "infra2/x.json",
        "x.json",
    ],
)
def test_anything_else_opentofu_reads_waits_for_the_owner(path: str) -> None:
    result = route([path, "tofu/dns.json"])
    assert result.plan
    assert result.environment == OWNER_ROUTE
    assert result.reasons == (f"changes `{path}`, which isn't a data file under `tofu/`",)


@pytest.mark.parametrize(
    "path",
    [
        "tofu/claude-settings/troupe.json",
        "tofu/claude-settings/website.json",
        "tofu/claude-settings/new-target.json",
        "tofu/claude-plugins.json",
    ],
)
def test_the_source_of_delivered_claude_settings_waits_for_the_owner(path: str) -> None:
    result = route([path, "tofu/dns.json"])
    assert result.plan
    assert result.environment == OWNER_ROUTE
    assert result.reasons == (
        f"changes `{path}`, the source of a file delivered to another repository",
    )


@pytest.mark.parametrize("path", ["tofu/claude-plugins.yml", "tofu/claude-settings.json"])
def test_data_named_like_the_delivered_sources_still_takes_the_member_route(path: str) -> None:
    assert route([path]).environment == MEMBER


def test_a_symlink_anywhere_waits_for_the_owner() -> None:
    result = route(["tofu/labels/x.json"], symlinks=("tofu/labels/x.json",))
    assert result.environment == OWNER_ROUTE
    assert result.reasons == ("makes `tofu/labels/x.json` a symlink",)


def test_a_path_with_a_newline_is_shown_escaped() -> None:
    """A reason is printed to $GITHUB_OUTPUT, so a newline in a path mustn't start a new line."""
    result = route(["tofu/x.tf\nenvironment=plan-pr-member"])
    assert result.environment == OWNER_ROUTE
    assert result.reasons == (
        "changes `tofu/x.tf\\nenvironment=plan-pr-member`, which isn't a data file under `tofu/`",
    )


def test_every_reason_is_listed() -> None:
    result = route(
        ["scripts/tofu.py", "tofu/x.tf", "tofu/l.json"],
        symlinks=("tofu/l.json",),
        association="NONE",
    )
    assert result.environment == OWNER_ROUTE
    assert len(result.reasons) == 4


@pytest.mark.tofu
def test_main_s_tf_code_calls_only_the_listed_file_functions_and_data_sources() -> None:
    """The member route rests on data files being only data: main's `.tf` code must not pass a
    value from one to anything that reads a file or reaches out, or a member could point it at
    /proc/self/environ. This lists each call of a file-reading function, with what its path comes
    from, and each data source; a new one fails here until it's checked and listed (design D3).
    It matches text, so it doesn't see a provider-defined function (`provider::`), which would
    need a provider change, and so the owner's route."""
    import re

    from conftest import REPO

    reads = re.compile(r"\b(?:file|filebase64|templatefile|fileset|filesha256|filemd5)\s*\(([^)]*)")
    data_sources = re.compile(r'^\s*data\s+"?([\w-]+)"?\s+"?([\w-]+)"?', re.MULTILINE)
    found = set()
    sources = set()
    for path in sorted((REPO / "tofu").rglob("*.tf")):
        if "probe" in path.relative_to(REPO / "tofu").parts:
            continue
        code = "\n".join(
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if not line.lstrip().startswith(("#", "//"))
        )
        for argument in reads.findall(code):
            found.add(argument.strip())
        sources.update(data_sources.findall(code))
    assert sources == {
        ("cloudflare_zone", "troupe_run"),
        ("cloudflare_dns_records", "troupe_run"),
    }
    # A literal path, or a name from fileset() over a directory a member route can't change
    # (org-profile/), or over tofu/dependabot (each file is itself data), or `source` from
    # guard_files and mutation_report_files (literal lists in guard_delivery.tf), or `repository`
    # from guard_targets (module names in guard_delivery.tf) for its own generated Claude settings.
    assert found == {
        '"${path.module}/../org-profile", "**"',
        '"${path.module}/../org-profile/${each.key}"',
        '"${path.module}/dependabot", "*.yml"',
        '"${path.module}/dependabot/${name}"',
        '"${path.module}/../${source}"',
        '"${path.module}/claude-settings/${repository}.json"',
        '"${path.module}/../scripts/mutation.json"',
        '"${path.module}/labels/github-defaults.json"',
        '"${path.module}/labels/workflow.json"',
        '"${path.module}/labels/kinds.json"',
        '"${path.module}/labels/dependabot.json"',
        '"${path.module}/descriptions.json"',
        '"${path.module}/required-checks.json"',
        '"${path.module}/labels/troupe.json"',
        '"${path.module}/labels/release.json"',
        '"${path.module}/milestones.json"',
        '"${path.module}/dns.json"',
    }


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


def repo_with_merge(
    tmp_path: Path, files: dict[str, str | None], links: dict[str, str] | None = None
) -> tuple[Path, str]:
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
    for name, target in (links or {}).items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).symlink_to(target)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "change")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    sha = git(repo, "rev-parse", "HEAD").stdout.strip()
    return repo, sha


def write_event(
    tmp_path: Path,
    association: str = "MEMBER",
    head: str = REPO_NAME,
    head_sha: str | None = None,
) -> Path:
    """The event for repo_with_merge's pull request: its head is the `pr` branch, unless given."""
    if head_sha is None:
        head_sha = git(tmp_path / "repo", "rev-parse", "pr").stdout.strip()
    path = tmp_path / "event.json"
    path.write_text(
        json.dumps(
            {
                "pull_request": {
                    "draft": False,
                    "author_association": association,
                    "user": {"login": "martin-at-hpsgd"},
                    "head": {"repo": {"full_name": head}, "sha": head_sha},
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
    repo, sha = repo_with_merge(tmp_path, {"tofu/dns.json": "{}\n"})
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


def test_the_script_sees_a_deleted_file(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/providers.tf": None})
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert result.returncode == 0, result.stderr
    assert outputs(result.stdout)["environment"] == OWNER_ROUTE


def test_the_script_sees_a_file_renamed_to_data(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(
        tmp_path, {"tofu/providers.tf": None, "tofu/x.json": 'provider "github" {}\n'}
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


@pytest.mark.parametrize(
    "name",
    ["tofu/a b.tf", "tofu/é.tf", 'tofu/q"uote.tf', "tofu/t\tab.tf", ".github/workflows/é.yml"],
)
def test_the_script_reads_a_path_git_would_quote(tmp_path: Path, name: str) -> None:
    """git quotes such paths, or tabs their header, unless read with -z (review of #508)."""
    repo, sha = repo_with_merge(tmp_path, {name: "x\n"})
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert result.returncode == 0, result.stderr
    found = outputs(result.stdout)
    assert found["environment"] == OWNER_ROUTE
    assert plan_route.shown(name) in found["reasons"]


@pytest.mark.parametrize("name", ["tofu/a b.json", "tofu/labels/é.json"])
def test_the_script_takes_a_data_file_of_any_name_on_the_member_route(
    tmp_path: Path, name: str
) -> None:
    repo, sha = repo_with_merge(tmp_path, {name: "{}\n"})
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert outputs(result.stdout)["environment"] == MEMBER


def test_the_script_sees_a_symlink(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {}, links={"tofu/env.json": "/proc/self/environ"})
    result = run_cli(repo, sha, write_event(tmp_path), tmp_path / "s.md")
    assert result.returncode == 0, result.stderr
    found = outputs(result.stdout)
    assert found["environment"] == OWNER_ROUTE
    assert found["reasons"] == "makes `tofu/env.json` a symlink"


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


def test_a_merge_commit_on_another_head_fails(tmp_path: Path) -> None:
    """GitHub remakes the merge commit after a push: one on the previous head isn't routed or
    planned, so its plan can't be posted for this push (review of #508)."""
    repo, sha = repo_with_merge(tmp_path, {"tofu/dns.json": "{}\n"})
    previous = git(repo, "rev-parse", "main~1").stdout.strip()
    result = run_cli(repo, sha, write_event(tmp_path, head_sha=previous), tmp_path / "s.md")
    assert result.returncode != 0
    assert "environment=" not in result.stdout
    assert "this push's head" in result.stderr


def test_an_event_that_can_t_be_read_fails(tmp_path: Path) -> None:
    repo, sha = repo_with_merge(tmp_path, {"tofu/org.tf": "x\n"})
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    result = run_cli(repo, sha, bad, tmp_path / "s.md")
    assert result.returncode != 0
    assert "environment=" not in result.stdout


# Property tests: across generated pull requests, whether it plans is plan_needed's answer for
# anything but a draft, Dependabot's or a fork; the member route needs a member and only data files
# under tofu/ among what OpenTofu reads; and adding anything else never takes the member route.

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
        "x.auto.tfvars.json",
        "README.md",
        "CLAUDE.md",
        "pyproject.toml",
        "uv.lock",
        "x.json",
        "x.yml",
        "x.yaml",
        "x.py",
        "x.md",
        "x_override.tf",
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
def test_the_member_route_needs_a_member_and_only_data_files(
    paths: list[str], association: str
) -> None:
    result = route(paths, association=association)
    if result.plan and result.environment == MEMBER:
        assert association in {"OWNER", "MEMBER"}
        for path in paths:
            assert plan_needed.never_read(path) or (
                path.startswith("tofu/")
                and path.endswith((".json", ".yml"))
                and not path.endswith((".tf.json", ".tfvars.json"))
                and not any(segment.startswith(".") for segment in path.split("/"))
            )
        assert result.reasons == ()
    if result.plan and result.environment == OWNER_ROUTE:
        assert result.reasons


@given(
    paths=PATHS,
    extra=st.sampled_from(
        ["scripts/x.py", ".github/x.yml", "tofu/versions.tf", "tofu/x.tf", "tofu/x.tf.json"]
    ),
)
def test_adding_anything_but_data_never_takes_the_member_route(
    paths: list[str], extra: str
) -> None:
    result = route([*paths, extra])
    assert result.plan
    assert result.environment == OWNER_ROUTE


@given(paths=PATHS)
def test_a_symlink_never_takes_the_member_route(paths: list[str]) -> None:
    result = route([*paths, "tofu/x.json"], symlinks=("tofu/x.json",))
    assert result.environment == OWNER_ROUTE
