"""Auto-merge's size limits leave out data and prose by kind, never by folder, cap test lines, and
leave out a lock or state file only beside its owner (spec: auto-merge, "Generated files and prose
don't count toward the line limit", "Test lines don't count toward the line limit";
limits-exclude-by-kind design D1 to D3; #649, #650, #651).

Each test replaces troupe#735's changed files (fixtures/auto_merge) with the scenario's, and gives
the folders' file names at the head and the merge base."""

import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from test_auto_merge_tests_and_scripts import CONFIG, file, opened, with_files

import auto_merge as am

pytestmark = pytest.mark.auto_merge


class Revisions:
    """Git data that answers only which files are in a folder: at the merge base, or the head."""

    def __init__(self, head: Mapping[str, list[str]], base: Mapping[str, list[str]]) -> None:
        self.head, self.base = head, base

    def merge_base(self, repository: str, number: int, head: str) -> str:
        return "base"

    def show(self, repository: str, revision: str, path: str) -> bytes | None:
        raise AssertionError("no file is read")

    def names(self, repository: str, revision: str, folder: str) -> list[str]:
        return (self.base if revision == "base" else self.head).get(folder, [])


def size(
    files: list[dict[str, Any]],
    head: Mapping[str, list[str]] | None = None,
    base: Mapping[str, list[str]] | None = None,
) -> am.Check:
    tape = with_files(opened("troupe", 735), 735, files)
    git = Revisions(head or {}, base or head or {})
    rules = CONFIG.repositories["troupe"]
    return am.size(am.PullRequest(am.Replay(tape), "troupe", 735, rules, lambda _: (0, 0), git))


def test_fixture_data_is_left_out_of_lines_and_files() -> None:
    check = size([file("tests/fixtures/milestones.json", 2000), file("src/a.py", 100)])
    assert check.ok, check.saw
    assert check.saw.startswith("lines 100/800, files 1/30")


def test_code_in_a_fixtures_folder_counts() -> None:
    check = size([file("fixtures/hooks/check.py", 900)])
    assert check.saw == "lines 900 > 800"


def test_code_under_openspec_or_docs_counts() -> None:
    files = [file("openspec/changes/x/split_tests.py", 300), file("docs/build.py", 600)]
    assert size(files).saw == "lines 900 > 800"


def test_a_lock_file_beside_its_owner_is_left_out() -> None:
    check = size([file("uv.lock", 3000), file("src/a.py", 100)], {"": ["pyproject.toml"]})
    assert check.saw.startswith("lines 100/800, files 1/30")


def test_a_lock_file_away_from_its_owner_counts() -> None:
    """Not beside an owner in the folder above it, nor beside one whose name only starts alike."""
    head = {"": ["pyproject.toml"], "scripts/x": ["pyproject.toml.bak"]}
    assert size([file("scripts/x/uv.lock", 900)], head).saw == "lines 900 > 800"


def test_terraform_s_files_are_left_out_beside_a_tf_file() -> None:
    files = [file("tofu/terraform.tfstate", 5000), file("tofu/.terraform.lock.hcl", 900)]
    assert size(files, {"tofu": ["main.tf", "terraform.tfstate"]}).ok
    assert size(files, {"tofu": ["terraform.tfstate"]}).saw == "lines 5900 > 800"


def test_a_deleted_lock_file_is_judged_at_the_merge_base() -> None:
    files = [
        file("packages/a/pyproject.toml", 20, status="removed"),
        file("packages/a/uv.lock", 3000, status="removed"),
    ]
    check = size(files, head={}, base={"packages/a": ["pyproject.toml", "uv.lock"]})
    assert check.saw.startswith("lines 20/800, files 1/30")


def test_a_lock_file_changed_while_its_owner_is_deleted_counts() -> None:
    """Only a deleted lock file is judged at the base (coordinator, 2026-12-24)."""
    files = [
        file("packages/a/pyproject.toml", 20, status="removed"),
        file("packages/a/uv.lock", 900),
    ]
    check = size(files, head={"packages/a": ["uv.lock"]}, base={"packages/a": ["pyproject.toml"]})
    assert check.saw == "lines 920 > 800"


def test_tests_past_their_own_limit_arent_queued() -> None:
    files = [file("src/a.py", 500), file("packages/troupe/tests/unit/test_a.py", 1700)]
    assert size(files).saw == "test lines 1700 > 1600"


def test_tests_within_their_limit_are_reported_with_it() -> None:
    files = [file("src/a.py", 500), file("packages/troupe/tests/unit/test_a.py", 1600)]
    check = size(files)
    assert check.ok, check.saw
    assert check.saw.startswith("lines 500/800 (+1600/1600 test), files 2/30")


def test_a_clone_lists_a_folder_s_files_only(tmp_path: Path) -> None:
    """Clones.names reads the tree at a revision: the folder's own files, not its folders' files
    or the folders themselves, and nothing for a folder that isn't there."""
    work = tmp_path / "work"
    for name in ("pyproject.toml", "uv.lock", "pkg/main.tf", "pkg/deep/x.tf", "pkg/sub.tf/y"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text("x\n", encoding="utf-8")
    run = ["git", "-C", str(work), "-c", "user.name=T", "-c", "user.email=t@example.com"]
    subprocess.run([*run[:3], "init", "-q"], check=True)
    subprocess.run([*run, "add", "-A"], check=True)
    subprocess.run([*run, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x"], check=True)
    sha = subprocess.run([*run[:3], "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    root = tmp_path / "clones"
    subprocess.run(
        ["git", "clone", "-q", "--bare", str(work), str(root / "troupe.git")], check=True
    )
    clones = am.Clones(root, "lizard")
    assert sorted(clones.names("troupe", sha.strip(), "")) == ["pyproject.toml", "uv.lock"]
    assert clones.names("troupe", sha.strip(), "pkg") == ["main.tf"]
    assert clones.names("troupe", sha.strip(), "nowhere") == []
    # Each folder is listed once per revision: with the clone gone, a second ask is answered.
    shutil.rmtree(root / "troupe.git")
    assert clones.names("troupe", sha.strip(), "pkg") == ["main.tf"]
