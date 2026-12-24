"""The review's plan step lists a file the base commit marks `generated-by` as data, and gives
every other file the kind it gave before (spec: pr-review; review-skips-generated-copies design
D3, D5, D6).

The differential tests run main's plan step from before the change, kept as a fixture, beside the
step as it was before the next change to the list (limits-exclude-by-kind, whose own differential
test is in test_claude_review_kinds.py), over a pull request that changes every path this
repository tracks, and compare what each lists."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO, clean_env, git
from test_claude_review_workflow import merged, plan_step, review

import generated_files

# The plan step at main 51143748, before generated-by: the old behaviour the invariant is checked
# against (design D6).
BEFORE = Path(__file__).parent / "fixtures" / "claude_review" / "plan-before-542.txt"
# The plan step at main 4beda3c9: generated-by, before limits-exclude-by-kind changed the list.
AFTER = Path(__file__).parent / "fixtures" / "claude_review" / "plan-before-649.txt"
# Paths that exercise the list's edges, beside the tracked ones.
EDGES = [
    "tofu/review.tf",
    "tofu/claude-plugins.json",
    "tofu/extra/thing.json",
    "notes/old-export.json",
    "fixtures/claude/stream-error",
    "tests/fixtures/conftest.py",
    "src/page.astro",
    "package.json",
    "tsconfig.base.json",
    "docs/guide.md",
    "LICENSE-THIRD-PARTY",
]
DATA_SUFFIXES = (".json", ".jsonl", ".ndjson", ".csv", ".tsv")


# Where a plan step's definitions end and its run begins.
MAIN = "if os.path.lexists(OUT):"


def tracked() -> list[str]:
    """Every path this repository tracks, by the index only (no file is read)."""
    done = git(REPO, "ls-files", "-z")
    return [p for p in done.stdout.split("\0") if p and p != ".gitattributes"]


def shapes() -> list[str]:
    """The tracked paths the end-to-end runs use: every one the list could make data, and one for
    each top directory and suffix, with the edge cases. Running all 1,400 takes minutes."""
    chosen, seen = set(EDGES) | set(generated_files.declarations()), set()
    for path in tracked():
        *folders, name = path.split("/")
        suffix = os.path.splitext(name)[1]
        if suffix in DATA_SUFFIXES or (not suffix and "fixtures" in folders):
            chosen.add(path)
        if (tuple(folders[:1]), suffix) not in seen:
            seen.add((tuple(folders[:1]), suffix))
            chosen.add(path)
    return sorted(chosen)


def definitions(step: str) -> dict[str, Any]:
    """A plan step's constants and functions, without running it."""
    assert step.count(MAIN) == 1
    found: dict[str, Any] = {}
    exec(step.split(MAIN)[0], found)  # noqa: S102 (the step is this repository's own code)
    return found


def plan(workspace: Path, step: str) -> dict[str, Any]:
    """Run a plan step's script in the workspace: its list of files, by path."""
    outputs = workspace.parent / "outputs"
    outputs.write_text("", encoding="utf-8")
    script = workspace.parent / "plan.py"
    script.write_text(step, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(script)], cwd=workspace, capture_output=True, text=True,
        encoding="utf-8", env={**clean_env(), "GITHUB_OUTPUT": str(outputs)}, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stdout + done.stderr
    listing = json.loads((workspace / ".review-diff" / "files.json").read_text(encoding="utf-8"))
    return {entry["path"]: entry for entry in listing["files"]}


def every_path(tmp_path: Path, attributes: bytes | None) -> Path:
    """A merge whose pull request changes each of shapes(), with the base's
    `.gitattributes` given (None: none, as in a repository with no generated files)."""
    paths = shapes()
    base = {path: f"{path}\nbase\n".encode() for path in paths}
    if attributes is not None:
        base[".gitattributes"] = attributes
    return merged(tmp_path, base, {path: f"{path}\nchanged\n".encode() for path in paths})


def before_and_after(tmp_path: Path, attributes: bytes | None) -> tuple[dict[str, Any], ...]:
    workspace = every_path(tmp_path, attributes)
    old = plan(workspace, BEFORE.read_text(encoding="utf-8"))
    new = plan(workspace, AFTER.read_text(encoding="utf-8"))
    return old, new


def test_the_fixture_is_main_s_plan_step_from_before_generated_by() -> None:
    """The old behaviour the differential tests compare against is the real step, not a copy
    written to pass: main's at 51143748, the commit the change started from."""
    text = BEFORE.read_text(encoding="utf-8")
    # The hash test_claude_review_workflow.py pinned for the plan step at 51143748.
    pinned = "21a6a5d21940357fece81bacd035082a31701842820b9c077ed24b9802ee3c9c"
    assert hashlib.sha256(text.encode()).hexdigest() == pinned


def test_the_declared_list_gives_every_tracked_path_the_kind_it_gave_before() -> None:
    """The list itself is unchanged: generated-by is read beside it, never folded into it."""
    old = definitions(BEFORE.read_text(encoding="utf-8"))["listed_kind"]
    new = definitions(AFTER.read_text(encoding="utf-8"))["listed_kind"]
    paths = tracked() + EDGES
    assert len(paths) > 1000
    assert [p for p in paths if old(p) != new(p)] == []


def test_with_no_generated_by_every_file_s_listing_is_as_before(tmp_path: Path) -> None:
    """As in a delivered repository with no generated files: nothing changes (design D6)."""
    old, new = before_and_after(tmp_path, None)
    assert old.keys() == new.keys()
    assert len(old) > 100
    differ = [path for path in old if old[path] != new[path]]
    assert differ == []


def test_with_the_base_s_generated_by_only_the_marked_files_change(tmp_path: Path) -> None:
    """With this repository's own .gitattributes in the base, the marked copies become data with
    their generator named, and nothing else moves (design D6)."""
    attributes = generated_files.render(generated_files.declarations()).encode()
    old, new = before_and_after(tmp_path, attributes)
    marked = generated_files.marked(REPO, sorted(old), clean_env())
    assert "tofu/claude-settings/troupe.json" in marked
    assert "tofu/claude-plugins.json" not in marked
    # Which part a file is read in moves when the marked copies leave the parts, so it's left out.
    old, new = unparted(old), unparted(new)
    assert sorted(p for p in old if old[p] != new[p]) == sorted(marked)
    for path, script in marked.items():
        assert new[path] == {**old[path], "kind": "data", "why": f"generated by {script}"}
        assert old[path]["kind"] == "source and test"


def unparted(listing: dict[str, Any]) -> dict[str, Any]:
    return {p: {k: v for k, v in e.items() if k != "part"} for p, e in listing.items()}


# Each scenario of the requirement, on a small merge, under the current step and main's.

ATTRIBUTES = b"tofu/claude-settings/*.json generated-by=scripts/claude_settings.py\n"
GENERATOR = {"scripts/claude_settings.py": b"GENERATES = ()\n", ".gitattributes": ATTRIBUTES}


def kinds(workspace: Path, step: str) -> dict[str, tuple[str | None, str | None]]:
    return {p: (e.get("kind"), e.get("why")) for p, e in plan(workspace, step).items()}


def current() -> str:
    return str(plan_step(review())["run"])


def test_a_generated_copy_is_data_naming_its_generator(tmp_path: Path) -> None:
    workspace = merged(
        tmp_path,
        {**GENERATOR, "tofu/claude-settings/troupe.json": b"{}\n", "gone/x": b"x\n"},
        {"tofu/claude-settings/troupe.json": b'{"a": 1}\n',
         "tofu/claude-settings/new.json": b"{}\n"},
    )  # fmt: skip
    generated = ("data", "generated by scripts/claude_settings.py")
    assert kinds(workspace, current()) == {
        "tofu/claude-settings/troupe.json": generated,
        "tofu/claude-settings/new.json": generated,
    }
    old = kinds(workspace, BEFORE.read_text(encoding="utf-8"))
    assert {k for k, _ in old.values()} == {"source and test"}


def test_a_deleted_generated_copy_is_data_too(tmp_path: Path) -> None:
    workspace = merged(
        tmp_path, {**GENERATOR, "tofu/claude-settings/old.json": b"{}\n"},
        {"tofu/claude-settings/old.json": None},
    )  # fmt: skip
    assert kinds(workspace, current()) == {
        "tofu/claude-settings/old.json": ("data", "generated by scripts/claude_settings.py")
    }


def test_the_policy_a_tf_file_and_the_generator_stay_source_and_test(tmp_path: Path) -> None:
    workspace = merged(
        tmp_path,
        {**GENERATOR, "tofu/claude-plugins.json": b"{}\n", "tofu/review.tf": b"x\n"},
        {"tofu/claude-plugins.json": b'{"a": 1}\n', "tofu/review.tf": b"y\n",
         "scripts/claude_settings.py": b"GENERATES = ('x',)\n"},
    )  # fmt: skip
    assert {k for k, _ in kinds(workspace, current()).values()} == {"source and test"}


def test_a_pull_request_can_t_mark_its_own_files_generated(tmp_path: Path) -> None:
    """Not by a root line, a nested .gitattributes or a macro: only the base's tree is read."""
    workspace = merged(
        tmp_path,
        {"scripts/x.py": b"x = 1\n"},
        {".gitattributes": b"[attr]gen generated-by=scripts/x.py\n* generated-by=scripts/x.py\n"
                           b"tofu/* gen\n",
         "scripts/.gitattributes": b"*.py generated-by=scripts/x.py\n",
         "scripts/x.py": b"x = 2\n", "tofu/thing.json": b"{}\n"},
    )  # fmt: skip
    assert kinds(workspace, current()) == kinds(workspace, BEFORE.read_text(encoding="utf-8"))
    assert kinds(workspace, current())["scripts/x.py"] == ("source and test", None)


@pytest.mark.parametrize(
    "attributes",
    [
        b"tofu/claude-settings/*.json generated-by\n",
        b"tofu/claude-settings/*.json generated-by=\n",
        b"tofu/claude-settings/*.json generated-by=scripts/missing.py\n",
        b"tofu/claude-settings/*.json generated-by=scripts\n",
        b"tofu/claude-settings/*.json -generated-by\n",
    ],
)
def test_an_attribute_naming_no_tracked_file_doesn_t_count(
    tmp_path: Path, attributes: bytes
) -> None:
    workspace = merged(
        tmp_path,
        {**GENERATOR, ".gitattributes": attributes, "tofu/claude-settings/t.json": b"{}\n",
         "fixtures/a.json": b"{}\n", "test.py": b"'a.json'\n"},
        {"tofu/claude-settings/t.json": b"[]\n", "fixtures/a.json": b"[]\n"},
    )  # fmt: skip
    found = kinds(workspace, current())
    assert found == kinds(workspace, BEFORE.read_text(encoding="utf-8"))
    assert found["tofu/claude-settings/t.json"] == ("source and test", None)
    assert found["fixtures/a.json"] == ("data", None)


def test_a_failing_attribute_read_stops_the_plan(tmp_path: Path) -> None:
    workspace = merged(tmp_path, GENERATOR, {"tofu/claude-settings/t.json": b"{}\n"})
    step = current().replace('"check-attr", "-z"', '"check-attr", "--no-such-option", "-z"')
    assert step != current()
    outputs = workspace.parent / "outputs"
    outputs.write_text("", encoding="utf-8")
    script = workspace.parent / "plan.py"
    script.write_text(step, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(script)], cwd=workspace, capture_output=True, text=True,
        encoding="utf-8", env={**clean_env(), "GITHUB_OUTPUT": str(outputs)}, check=False,
    )  # fmt: skip
    assert done.returncode == 1
    assert done.stdout.startswith("::error title=Diff not made::git check-attr exited with")
