"""The review's plan step skips a lock or state file only beside the file that owns it, and gives
a file its kind by what it is, never by its folder or the start of its name (spec: pr-review;
limits-exclude-by-kind design D3, D4).

The differential test runs main's plan step from before the change, kept as a fixture, beside the
current one, and checks that the only paths whose kind moved are the ones D4 names."""

import hashlib
import os
import tomllib
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO
from test_claude_review_generated import definitions, tracked
from test_claude_review_workflow import merged, plan_step, review, run_diff

# The plan step at main 4beda3c9, before this change.
BEFORE = Path(__file__).parent / "fixtures" / "claude_review" / "plan-before-649.txt"
# Paths that exercise the list's edges, beside the tracked ones.
EDGES = [
    "openspec/changes/x/move_tests.py",
    "openspec/changes/x/test-kinds.json",
    "openspec/changes/x/.openspec.yaml",
    "openspec/config.yaml",
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "LICENSE.py",
    "LICENSE_check.sh",
    "LICENSE-THIRD-PARTY",
    "plugins/runner-openai/LICENSE-CONTENT",
    "fixtures/claude/stream-error",
    "plugins/r/fixtures/claude/stream-error",
    "fixtures/a/events.json",
    "tests/fixtures/conftest.py",
    "src/x.py",
]


def current() -> str:
    return str(plan_step(review())["run"])


def moved_by_d4(path: str) -> bool:
    """Whether D4 changes this path's kind as the declared list gives it: code under openspec/, a
    name that only starts like a licence, or a suffixless file in a fixtures folder."""
    *folders, name = path.split("/")
    if name.endswith((".md", ".mdx", ".txt", ".svg")):
        return False
    if folders[:1] == ["openspec"]:
        return not name.endswith(".yaml")
    if name.startswith("LICENSE"):
        return name not in ("LICENSE", "LICENSE.md", "LICENSE.txt")
    return "fixtures" in folders and not os.path.splitext(name)[1]


def test_the_fixture_is_main_s_plan_step_from_before_this_change() -> None:
    """The old behaviour compared against is the real step: main's at 4beda3c9."""
    text = BEFORE.read_text(encoding="utf-8")
    # The hash test_claude_review_workflow.py pinned for the plan step at 4beda3c9.
    pinned = "b8662186200f6c57ff562ea8036ada444647b665eb475bf2b80839456f45221c"
    assert hashlib.sha256(text.encode()).hexdigest() == pinned


def test_only_the_paths_d4_names_change_kind() -> None:
    old = definitions(BEFORE.read_text(encoding="utf-8"))["listed_kind"]
    new = definitions(current())["listed_kind"]
    paths = tracked() + EDGES
    assert len(paths) > 1000
    moved = sorted(p for p in paths if old(p) != new(p))
    assert moved == sorted(p for p in paths if moved_by_d4(p))
    # This repository's own suffixless fixtures are among them, now source and test. JSON under
    # openspec/ is data, which the plan step reads as source and test unless code outside openspec/
    # names it; everything else that moved is source and test.
    assert "scripts/tests/fixtures/openspec-strict/pass/status" in moved
    assert new("scripts/tests/fixtures/openspec-strict/pass/status") == "source and test"
    assert {p: new(p) for p in moved if new(p) != "source and test"} == {
        "openspec/changes/x/test-kinds.json": "data"
    }


def kinds(data: dict[str, Any]) -> dict[str, str | None]:
    return {f["path"]: f.get("kind") for f in data["files"]}


USES = b"open('replies.json'); open('events.json'); open('stream-error'); load('run.jsonl')\n"


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("src/runner/conversation.py", "source and test"),
        ("tests/test_conversation.py", "source and test"),
        (".github/workflows/ci.yml", "source and test"),
        ("src/pages/index.astro", "source and test"),
        ("pyproject.toml", "source and test"),
        ("README.md.py", "source and test"),
        ("fixtures.py", "source and test"),
        # Code in a fixtures folder is code, with a suffix or without one.
        ("tests/fixtures/conftest.py", "source and test"),
        ("plugins/r/fixtures/claude/stream-error", "source and test"),
        # JSON that configures something (owner, 2026-11-11).
        ("package.json", "source and test"),
        ("web/tsconfig.base.json", "source and test"),
        ("tofu/required-checks.json", "source and test"),
        (".github/dependabot.json", "source and test"),
        # Prose.
        ("README.md", "prose"),
        ("contributing/runners.md", "prose"),
        ("docs/page.mdx", "prose"),
        ("notes.txt", "prose"),
        ("public/logo.svg", "prose"),
        ("LICENSE", "prose"),
        ("LICENSE.md", "prose"),
        ("LICENSE.txt", "prose"),
        ("openspec/changes/x/.openspec.yaml", "prose"),
        ("openspec/config.yaml", "prose"),
        ("openspec/specs/pr-review/spec.md", "prose"),
        # Code under openspec/, and names that only start like a licence, are code (D4).
        ("openspec/changes/x/move_tests.py", "source and test"),
        ("LICENSE.py", "source and test"),
        ("LICENSE_check.sh", "source and test"),
        ("plugins/runner-openai/LICENSE-CONTENT", "source and test"),
        # Data that a test names.
        ("fixtures/responses/refusal/replies.json", "data"),
        ("plugins/r/fixtures/ollama/thinking/events.json", "data"),
        ("streams/run.jsonl", "data"),
    ],
)
def test_each_file_s_kind_comes_from_the_declared_list(
    tmp_path: Path, path: str, kind: str
) -> None:
    workspace = merged(tmp_path, {}, {path: b"a\nb\n", "tests/test_uses.py": USES})
    done, data, _ = run_diff(workspace)
    assert done.returncode == 0, done.stdout + done.stderr
    assert data is not None
    assert kinds(data)[path] == kind


def test_files_with_nothing_to_read_have_no_kind(tmp_path: Path) -> None:
    workspace = merged(
        tmp_path,
        {"uv.lock": b"a\n", "pyproject.toml": b""},
        {"uv.lock": b"b\n", "logo.png": b"\x89PNG\r\n\x1a\n\0\xff\xfe", "pkg/__init__.py": b""},
    )
    done, data, _ = run_diff(workspace)
    assert done.returncode == 0, done.stdout + done.stderr
    assert data is not None
    assert kinds(data) == {"uv.lock": None, "logo.png": None, "pkg/__init__.py": None}


# The skip list: a lock or state file beside its owner, at the commit it's read from (D3).


def listing(
    tmp_path: Path, base: dict[str, bytes], head: dict[str, bytes | None]
) -> dict[str, tuple[str | None, str | None]]:
    done, data, _ = run_diff(merged(tmp_path, base, head))
    assert done.returncode == 0, done.stdout + done.stderr
    assert data is not None
    return {f["path"]: (f.get("skipped"), f.get("kind")) for f in data["files"]}


SKIPPED = ("on the skip list", None)
READ = (None, "source and test")


def test_a_lockfile_and_a_binary_file_need_nothing_read(tmp_path: Path) -> None:
    found = listing(
        tmp_path,
        {"uv.lock": b"a\n", "pyproject.toml": b"", "tofu/terraform.tfstate": b"{}\n",
         "tofu/.terraform.lock.hcl": b"a\n", "tofu/main.tf": b""},
        {"uv.lock": b"b\n", "tofu/terraform.tfstate": b'{"v": 2}\n',
         "tofu/.terraform.lock.hcl": b"b\n", "blob.bin": bytes(range(256))},
    )  # fmt: skip
    assert found == {
        "uv.lock": SKIPPED,
        "tofu/terraform.tfstate": SKIPPED,
        "tofu/.terraform.lock.hcl": SKIPPED,
        "blob.bin": ("binary", None),
    }


def test_a_lock_file_s_name_away_from_its_owner_is_read(tmp_path: Path) -> None:
    """Not beside its owner, nor beside an owner one folder up or down, nor beside a folder that
    only has the owner's name."""
    found = listing(
        tmp_path,
        {"pyproject.toml": b"", "docs/sub/main.tf": b"", "web/package.json/x": b""},
        {"scripts/x/uv.lock": b"a\n", "docs/terraform.tfstate": b"{}\n",
         "web/package-lock.json": b"{}\n"},
    )  # fmt: skip
    assert found == {
        "scripts/x/uv.lock": READ,
        "docs/terraform.tfstate": READ,
        "web/package-lock.json": READ,
    }


def test_a_deleted_lock_file_and_its_owner_need_nothing_read(tmp_path: Path) -> None:
    found = listing(
        tmp_path,
        {"web/package.json": b"{}\n", "web/package-lock.json": b"{}\n"},
        {"web/package.json": None, "web/package-lock.json": None},
    )
    assert found["web/package-lock.json"] == SKIPPED


def test_a_lock_file_changed_while_its_owner_is_deleted_is_read(tmp_path: Path) -> None:
    """Only a deleted lock file is judged at the base (coordinator, 2026-12-24): one added or
    changed in the pull request that deletes its owner is read."""
    found = listing(
        tmp_path,
        {"a/pyproject.toml": b"", "a/uv.lock": b"a\n", "b/pyproject.toml": b""},
        {"a/pyproject.toml": None, "a/uv.lock": b"b\n", "b/pyproject.toml": None,
         "b/uv.lock": b"new\n"},
    )  # fmt: skip
    assert (found["a/uv.lock"], found["b/uv.lock"]) == (READ, READ)


def test_an_owner_the_pull_request_adds_counts(tmp_path: Path) -> None:
    found = listing(tmp_path, {}, {"pkg/pyproject.toml": b"", "pkg/uv.lock": b"a\n"})
    assert found["pkg/uv.lock"] == SKIPPED


@pytest.mark.auto_merge
def test_the_skip_list_is_auto_merge_s_lock_files() -> None:
    """The workflow runs in each repository and can't read auto-merge.toml, so the pairs are
    written twice, and held to each other here (D3)."""
    skip = definitions(current())["REVIEW_SKIP"]
    config = tomllib.loads((REPO / "auto-merge.toml").read_text(encoding="utf-8"))
    assert skip == config["defaults"]["lockfiles"]
    assert set(skip) == {"uv.lock", "package-lock.json", ".terraform.lock.hcl", "terraform.tfstate"}
