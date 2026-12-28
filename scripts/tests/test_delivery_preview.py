"""The delivery preview: what a delivery would write to each target, what it changes there, and
running the target's own entry point on the result (spec: guard-delivery; delivery-preview design).
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO

import delivery_preview
from delivery_preview import Changes, File, RunOptions

# OpenTofu reads tofu/dependabot/, tofu/claude-settings/ and scripts/mutation.json in its own
# process, which guard_pytest can't see, so the tags are by hand.
pytestmark = [
    pytest.mark.tofu,
    pytest.mark.mutation,
    pytest.mark.dependabot,
    pytest.mark.claude_plugins,
]

SETTINGS = ".claude/settings.json"

LIST = ".github/guard-delivery.json"
PATH = {"PATH": os.environ.get("PATH", "")}
GITHUB = PATH | {"GITHUB_ACTIONS": "true"}

# The commit that merged #456, before #458 delivered scripts/runner_capacity.py.
BEFORE_RUNNER_CAPACITY = "f9fcb187d9ae5a968920985335e4d5d0582f1c2a"


@pytest.fixture(scope="module")
def delivery() -> delivery_preview.Delivery:
    return delivery_preview.load_delivery(None)


def write(root: Path, path: str, content: str, executable: bool = False) -> None:
    there = root / path
    there.parent.mkdir(parents=True, exist_ok=True)
    there.write_text(content, encoding="utf-8")
    there.chmod(0o755 if executable else 0o644)


def materialise(root: Path, files: dict[str, File]) -> None:
    for path, file in files.items():
        write(root, path, file.content, file.executable)


# What the delivery holds


def test_each_target_receives_exactly_what_its_delivered_list_names(
    delivery: delivery_preview.Delivery,
) -> None:
    assert sorted(delivery) == ["claude-plugins", "troupe", "website"]
    for name, files in delivery.items():
        assert sorted(json.loads(files[LIST].content)["files"]) == sorted(files), name
        assert ".github/dependabot.yml" in files, name


def test_the_hooks_are_executable_and_the_rest_is_not(delivery: delivery_preview.Delivery) -> None:
    for name, files in delivery.items():
        running = {path for path, file in files.items() if file.executable}
        assert running == {p for p in files if p.startswith(".githooks/")}, name
        assert running, name


def test_a_delivered_file_has_its_sources_content(delivery: delivery_preview.Delivery) -> None:
    for path, file in delivery["troupe"].items():
        if path not in (LIST, ".github/dependabot.yml", SETTINGS):
            assert file.content == (REPO / path).read_text(encoding="utf-8"), path
    dependabot = (REPO / "tofu" / "dependabot" / "troupe.yml").read_text(encoding="utf-8")
    assert delivery["troupe"][".github/dependabot.yml"].content == dependabot


def test_each_target_gets_its_own_generated_claude_settings(
    delivery: delivery_preview.Delivery,
) -> None:
    for name, files in delivery.items():
        generated = (REPO / "tofu" / "claude-settings" / f"{name}.json").read_text(encoding="utf-8")
        assert files[SETTINGS].content == generated, name
        assert not files[SETTINGS].executable, name
    plugins = {
        name: json.loads(f[SETTINGS].content)["enabledPlugins"] for name, f in delivery.items()
    }
    assert "troupe-decisions@troupe-run" in plugins["troupe"]
    assert "troupe-decisions@troupe-run" not in plugins["website"]
    for name, enabled in plugins.items():
        assert "troupe-rules@troupe-run" in enabled, name


def test_a_target_with_no_generated_claude_settings_fails_naming_the_file(tmp_path: Path) -> None:
    for entry in delivery_preview.SOURCE_DIRS:
        (tmp_path / entry).symlink_to(REPO / entry, target_is_directory=True)
    tofu = tmp_path / "tofu"
    tofu.mkdir()
    for name in ("guard_delivery.tf", "repositories.tf", "dependabot.tf"):
        shutil.copy(REPO / "tofu" / name, tofu / name)
    (tofu / "dependabot").symlink_to(REPO / "tofu" / "dependabot", target_is_directory=True)
    (tofu / "claude-settings").mkdir()
    for name in ("troupe", "claude-plugins"):
        shutil.copy(REPO / "tofu" / "claude-settings" / f"{name}.json", tofu / "claude-settings")
    with pytest.raises(delivery_preview.PreviewError, match=r"claude-settings/website\.json"):
        delivery_preview.evaluate(tmp_path)


def test_another_revision_is_evaluated_from_its_own_tree(
    delivery: delivery_preview.Delivery,
) -> None:
    older = delivery_preview.load_delivery(BEFORE_RUNNER_CAPACITY)
    assert "scripts/runner_capacity.py" in delivery["troupe"]
    assert "scripts/runner_capacity.py" not in older["troupe"]
    assert "scripts/runner_capacity.py" not in older["website"]


def test_an_unknown_revision_is_an_error_naming_it() -> None:
    with pytest.raises(delivery_preview.PreviewError, match="git archive no-such-rev"):
        delivery_preview.load_delivery("no-such-rev")


def test_no_tofu_is_an_error_saying_how_to_fix_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    with pytest.raises(delivery_preview.PreviewError, match="install OpenTofu"):
        delivery_preview.evaluate(REPO)


# What it changes in a target

FILES = {
    "scripts/guard.py": File("print('guard')\n", False),
    ".githooks/pre-commit": File("#!/bin/sh\n", True),
    LIST: File(json.dumps({"files": ["scripts/guard.py", ".githooks/pre-commit", LIST]}), False),
}


def test_a_target_that_already_holds_the_delivery_is_unchanged(tmp_path: Path) -> None:
    materialise(tmp_path, FILES)
    assert delivery_preview.changes(FILES, tmp_path).empty


def test_one_byte_of_difference_is_a_change(tmp_path: Path) -> None:
    materialise(tmp_path, FILES)
    write(tmp_path, "scripts/guard.py", "print('guard') \n")
    assert delivery_preview.changes(FILES, tmp_path) == Changes(("scripts/guard.py",), ())


def test_a_mode_difference_is_a_change(tmp_path: Path) -> None:
    materialise(tmp_path, FILES)
    (tmp_path / ".githooks" / "pre-commit").chmod(0o644)
    assert delivery_preview.changes(FILES, tmp_path) == Changes((".githooks/pre-commit",), ())


def test_a_file_the_old_list_names_and_the_new_one_doesnt_is_dropped(tmp_path: Path) -> None:
    materialise(tmp_path, FILES)
    write(tmp_path, "scripts/mutation_run.py", "old\n")
    old = ["scripts/guard.py", ".githooks/pre-commit", "scripts/mutation_run.py", LIST]
    write(tmp_path, LIST, json.dumps({"files": old}))
    assert delivery_preview.changes(FILES, tmp_path) == Changes(
        (LIST,), ("scripts/mutation_run.py",)
    )


def test_a_target_before_its_first_delivery_gets_every_file(tmp_path: Path) -> None:
    assert delivery_preview.changes(FILES, tmp_path) == Changes(tuple(sorted(FILES)), ())


def test_a_list_that_isnt_a_delivery_list_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, LIST, "[]")
    with pytest.raises(delivery_preview.PreviewError, match="isn't a delivery list"):
        delivery_preview.changes(FILES, tmp_path)


def test_the_overlay_writes_changes_with_their_mode_and_deletes_dropped_files(
    tmp_path: Path,
) -> None:
    write(tmp_path, "scripts/mutation_run.py", "old\n")
    found = Changes((".githooks/pre-commit", "scripts/guard.py"), ("scripts/mutation_run.py",))
    delivery_preview.overlay(FILES, found, tmp_path)
    assert (tmp_path / "scripts" / "guard.py").read_text() == "print('guard')\n"
    assert delivery_preview.executable(tmp_path / ".githooks" / "pre-commit")
    assert not delivery_preview.executable(tmp_path / "scripts" / "guard.py")
    assert not (tmp_path / "scripts" / "mutation_run.py").exists()
    assert not (tmp_path / LIST).exists(), "only the changed files are written"


# Running the target's entry point

needs_uv = pytest.mark.skipif(shutil.which("uv") is None, reason="the entry point runs under uv")


def entry_point(root: Path, body: str) -> None:
    write(root, "scripts/check.py", body)


ACCEPTS = (
    "import argparse, sys\n"
    "p = argparse.ArgumentParser()\n"
    "p.add_argument('--delivery', action='store_true', required=True)\n"
    "p.parse_args()\n"
    "print('guard.py says', open('scripts/guard.py').read().strip())\n"
    "sys.exit({code})\n"
)
REFUSES = "import argparse\nargparse.ArgumentParser().parse_args()\n"


def options(**overrides: object) -> RunOptions:
    values: dict[str, object] = {
        "name": "troupe",
        "source": None,
        "ref": "main",
        "directory": None,
        "entry_point_from": None,
    }
    values.update(overrides)
    return RunOptions(**values)  # type: ignore[arg-type]


@needs_uv
def test_a_passing_entry_point_runs_on_the_overlaid_tree(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    entry_point(tmp_path, ACCEPTS.format(code=0))
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, PATH) == 0
    out = capfd.readouterr().out
    assert "guard.py says print('guard')" in out
    assert "troupe: uv run scripts/check.py --delivery passed" in out


@needs_uv
def test_a_failing_entry_point_fails_naming_the_target_and_its_exit(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    entry_point(tmp_path, ACCEPTS.format(code=3))
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, GITHUB) == 1
    out = capfd.readouterr().out
    assert "::error::troupe: uv run scripts/check.py --delivery failed (exit 3)" in out


@needs_uv
def test_the_error_is_plain_text_outside_github_actions(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    entry_point(tmp_path, ACCEPTS.format(code=3))
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, PATH) == 1
    out = capfd.readouterr().out
    assert "\ntroupe: uv run scripts/check.py --delivery failed (exit 3)" in out
    assert "::error::" not in out


@needs_uv
def test_a_check_py_without_delivery_fails_with_its_usage_error_shown(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    entry_point(tmp_path, REFUSES)
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, GITHUB) == 1
    captured = capfd.readouterr()
    assert "unrecognized arguments: --delivery" in captured.err
    assert "troupe: uv run scripts/check.py --delivery failed (exit 2)" in captured.out


def test_no_check_py_is_an_error_naming_the_target(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, GITHUB) == 1
    out = capfd.readouterr().out
    assert "::error::troupe: no scripts/check.py, so the delivery can't be checked" in out


def test_an_unchanged_target_runs_nothing_and_says_so(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    materialise(tmp_path, FILES)
    entry_point(tmp_path, "raise SystemExit('the entry point ran')\n")
    assert delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, GITHUB) == 0
    out = capfd.readouterr().out
    assert "::notice::troupe: the delivery changes nothing on its main" in out
    assert "the entry point ran" not in out


@needs_uv
def test_a_replay_copies_the_entry_point_in_first(tmp_path: Path) -> None:
    target, elsewhere = tmp_path / "target", tmp_path / "check.py"
    entry_point(target, REFUSES)
    elsewhere.write_text(ACCEPTS.format(code=0), encoding="utf-8")
    run = options(entry_point_from=elsewhere)
    assert delivery_preview.run_in(run, {"troupe": FILES}, target, PATH) == 0


def test_the_entry_point_doesnt_inherit_this_repositorys_environment() -> None:
    env = PATH | {"VIRTUAL_ENV": sys.prefix, "UV_PROJECT_ENVIRONMENT": ".venv", "PYTHONPATH": "x"}
    assert delivery_preview.entry_point_env(env) == PATH


def test_no_uv_is_an_error_saying_how_to_fix_it(tmp_path: Path) -> None:
    entry_point(tmp_path, ACCEPTS.format(code=0))
    with pytest.raises(delivery_preview.PreviewError, match="Fix: install uv"):
        delivery_preview.run_in(options(), {"troupe": FILES}, tmp_path, {"PATH": str(tmp_path)})


def test_a_target_that_isnt_a_guard_target_is_an_error(
    delivery: delivery_preview.Delivery, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(delivery_preview, "load_delivery", lambda _source: delivery)
    with pytest.raises(
        delivery_preview.PreviewError, match="the targets are claude-plugins, troupe, website"
    ):
        delivery_preview.run(options(name="dotgithub"), {})


# Which targets change, for CI's matrix


def fetcher(trees: dict[str, dict[str, File]]) -> delivery_preview.Fetch:
    def fetch(name: str, ref: str, into: Path) -> Path:
        assert ref == "main"
        root = into / name
        materialise(root, trees[name])
        return root

    return fetch


def test_no_target_changed(capfd: pytest.CaptureFixture[str]) -> None:
    delivery = {"troupe": FILES, "website": FILES}
    found = delivery_preview.changed_targets(delivery, GITHUB, fetcher(delivery))
    assert found == []
    err = capfd.readouterr().err
    assert "::notice::troupe: the delivery changes nothing" in err
    assert "::notice::website: the delivery changes nothing" in err


def test_one_target_changed_names_it_and_what_changes(capfd: pytest.CaptureFixture[str]) -> None:
    old = dict(FILES) | {"scripts/guard.py": File("print('old')\n", False)}
    found = delivery_preview.changed_targets(
        {"troupe": FILES, "website": FILES}, {}, fetcher({"troupe": old, "website": FILES})
    )
    assert found == ["troupe"]
    assert "troupe: the delivery changes scripts/guard.py" in capfd.readouterr().err


def test_both_targets_changed() -> None:
    found = delivery_preview.changed_targets(
        {"troupe": FILES, "website": FILES}, {}, fetcher({"troupe": {}, "website": {}})
    )
    assert found == ["troupe", "website"]


def test_a_failed_evaluation_fails_and_prints_no_targets(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    assert delivery_preview.main(["changed"], GITHUB) == 2
    captured = capfd.readouterr()
    assert "targets=" not in captured.out
    assert "::error::delivery preview: tofu isn't on the PATH" in captured.err


def test_deliveries_prints_each_targets_files_as_json() -> None:
    done = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "delivery_preview.py"), "deliveries"],
        capture_output=True,
        text=True,
        check=True,
    )
    printed = json.loads(done.stdout)
    assert printed["troupe"][".githooks/pre-commit"]["executable"] is True
    assert printed["website"]["scripts/guard.py"]["content"] == (
        REPO / "scripts" / "guard.py"
    ).read_text(encoding="utf-8")


def test_run_on_a_directory_that_already_holds_the_delivery_passes_without_running(
    tmp_path: Path, capfd: pytest.CaptureFixture[str], delivery: delivery_preview.Delivery
) -> None:
    materialise(tmp_path, delivery["website"])
    assert (
        delivery_preview.main(["run", "--target", "website", "--target-dir", str(tmp_path)], PATH)
        == 0
    )
    assert "website: the delivery changes nothing" in capfd.readouterr().out
