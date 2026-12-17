"""The guard's modules: the files scripts/guard.py imports are GUARD_MODULES, every one of them is
delivered with it, and a change to any of them runs the guard's tests (spec: guard-delivery, "The
guard's modules are delivered with it"; split-guard-modules design D4)."""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO, SCRIPTS

import guard
import guard_tests_needed
import tofu_text

GUARD_DELIVERY_TF = REPO / "tofu" / "guard_delivery.tf"
PROBE_TF = REPO / "tofu" / "probe" / "main.tf"


def imported_modules(entry: Path) -> set[str]:
    """Every scripts/guard_*.py module ``entry`` imports, directly or through another module,
    as a repository path."""
    found: set[str] = set()
    pending = [entry]
    while pending:
        tree = ast.parse(pending.pop().read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = (
                [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else []
            )
            for name in names:
                path = f"scripts/{name}.py"
                if name.startswith("guard_") and path not in found and (REPO / path).is_file():
                    found.add(path)
                    pending.append(REPO / path)
    return found


def undelivered(modules: set[str], tf_text: str) -> list[str]:
    delivered = set(tofu_text.guard_files(tf_text))
    return sorted(module for module in modules if module not in delivered)


def test_guard_modules_is_every_module_guard_py_imports() -> None:
    assert imported_modules(SCRIPTS / "guard.py") == set(guard.GUARD_MODULES)


@pytest.mark.tofu
def test_every_module_is_delivered_with_the_guard() -> None:
    tf_text = GUARD_DELIVERY_TF.read_text(encoding="utf-8")
    assert "scripts/guard.py" in tofu_text.guard_files(tf_text)
    assert undelivered(set(guard.GUARD_MODULES), tf_text) == []


def test_a_module_left_out_of_the_delivery_is_named() -> None:
    tf_text = 'guard_files = toset([\n  "scripts/guard.py",\n  "scripts/guard_facts.py",\n])\n'
    assert undelivered({"scripts/guard_facts.py", "scripts/guard_shell.py"}, tf_text) == [
        "scripts/guard_shell.py"
    ]


def probe_guard_files(tf_text: str) -> set[str]:
    """The paths in tofu/probe/main.tf's ``probe_guard_files`` list."""
    _, found, rest = tf_text.partition("probe_guard_files = [")
    assert found, "tofu/probe/main.tf has no probe_guard_files list"
    body, _, _ = rest.partition("]")
    return set(re.findall(r'"([^"]+)"', body))


@pytest.mark.tofu
def test_the_delivery_probe_delivers_the_guard_with_every_module() -> None:
    """The probe delivers the guard the way the live delivery does, so a probe run gets a guard.py
    that can import its modules."""
    tf_text = PROBE_TF.read_text(encoding="utf-8")
    assert probe_guard_files(tf_text) == {"scripts/guard.py", *guard.GUARD_MODULES}


def test_a_change_to_any_module_runs_the_guard_s_tests() -> None:
    assert [m for m in guard.GUARD_MODULES if not guard_tests_needed.depends_on(m)] == []


def test_running_the_guard_writes_no_bytecode_beside_it(tmp_path: Path) -> None:
    """Imported modules would be cached in scripts/__pycache__ of the repository running the hook;
    the single guard.py, run as __main__, never was (split-guard-modules design D1)."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    for path in ("scripts/guard.py", *guard.GUARD_MODULES):
        (tmp_path / path).write_bytes((REPO / path).read_bytes())
    result = subprocess.run(
        [sys.executable, str(scripts / "guard.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
        env={k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"},
    )
    assert result.returncode == 0, result.stderr
    assert not (scripts / "__pycache__").exists()


def top_level_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def reexported(tree: ast.Module) -> set[str]:
    """What guard.py defines, or imports from a module as `name as name` (which mypy treats as
    exported)."""
    names = top_level_names(tree)
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("guard_"):
            names.update(alias.name for alias in node.names if alias.asname == alias.name)
    return names


def test_every_public_name_of_a_module_is_readable_as_guard_x() -> None:
    """Everything in the single guard.py was readable as guard.X, and each target's own scripts
    read names this repository doesn't (openspec_pinned.py's OPENSPEC_PIN, troupe's
    reserved_release_branch), so guard.py re-exports every public name of every module, where
    mypy sees it (split-guard-modules design D2, task 3.5)."""
    exported = reexported(ast.parse((SCRIPTS / "guard.py").read_text(encoding="utf-8")))
    missing = sorted(
        f"{module}: {name}"
        for module in guard.GUARD_MODULES
        for name in top_level_names(ast.parse((REPO / module).read_text(encoding="utf-8")))
        if not name.startswith("_") and name not in exported
    )
    assert missing == []
