"""Check that every place this repository's scripts, and the scripts it delivers, run names the
supported Python.

Spec: python-pin. The supported Python is the lower bound of `requires-python` in pyproject.toml
(pin-script-python design D1), the one place it's decided. This module holds every other place to
it: ruff's and mypy's targets; each `--python` in a workflow, a git hook or .claude/settings.json,
which every `uv run --no-project` there must have (D2); `--no-config` on each such call in a
workflow, so a pull request's checkout can't choose uv's settings (D3a); no workflow running the
runner's own `python3` (D3); and the guard's test matrix, the supported Python alone or, during a
transition, it and the next version, with each setup-uv `python-version` one the matrix names (D5,
D6; python-3-15-only design D2). Each problem names the file, the line and what it needs. It runs
as a test (scripts/tests/test_python_pin.py), inside scripts/check.py.

Standard library only, like the guard, and text rather than YAML, so each line number is exact.
"""

import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

PYPROJECT = "pyproject.toml"
CI = ".github/workflows/ci.yml"
WORKFLOWS = ".github/workflows"
HOOKS = ".githooks"
SETTINGS = ".claude/settings.json"
RULE = 'docs/tool-versions.md, "Supported Python"'

_BOUND = re.compile(r"\s*>=\s*3\.(0|[1-9][0-9]*)\s*")
"""The one form the bound may take: a lower bound only, so nothing is guessed."""
_PYTHON_FLAG = re.compile(r"--python[= ]+([^\s\"']+)")
_UV_NO_PROJECT = re.compile(r"\buv run\b[^\n]*--no-project")
_BARE_PYTHON3 = re.compile(r"(?<![\w./-])python3(?![\w.-])")
"""python3 as a word: a command or a `shell:`, not part of a path such as bin/python3.15."""
_SETUP_PIN = re.compile(r"^\s*python-version:\s*[\"']?([^\"'\s#]+)")
_MATRIX = re.compile(r"^\s*python:\s*\[(.*)\]\s*$")
_ENTRY = re.compile(r"[\"'](3\.(?:0|[1-9][0-9]*))[\"']")


class BoundError(ValueError):
    """pyproject.toml's requires-python isn't of the one accepted form."""


def supported(root: Path) -> str:
    """The supported Python, `3.X`, from pyproject.toml's `requires-python = ">=3.X"`."""
    project = _pyproject(root).get("project", {})
    value = project.get("requires-python")
    match = _BOUND.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise BoundError(
            f'{PYPROJECT} has requires-python = "{value}": it must be ">=3.X", whose 3.X is the '
            "Python every script here and every delivered script runs on (spec: python-pin)."
        )
    return f"3.{match[1]}"


def problems(root: Path) -> list[str]:
    """Every place that disagrees with the supported Python. A malformed bound is the only
    problem reported, since nothing else can be checked against it."""
    try:
        version = supported(root)
    except BoundError as error:
        return [str(error)]
    matrix_problems, matrix = _matrix(root, version)
    found = _tool_problems(root, version)
    for path in _pinned_files(root):
        found.extend(_pin_problems(root, path, version))
    for path in sorted((root / WORKFLOWS).glob("*.yml")):
        found.extend(_workflow_problems(root, path, version, matrix))
    found.extend(matrix_problems)
    return found


def _next(version: str) -> str:
    return f"3.{int(version.split('.')[1]) + 1}"


def _pyproject(root: Path) -> dict[str, Any]:
    return tomllib.loads((root / PYPROJECT).read_text(encoding="utf-8"))


def _tool_problems(root: Path, version: str) -> list[str]:
    tool = _pyproject(root).get("tool", {})
    target = tool.get("ruff", {}).get("target-version")
    mypy = tool.get("mypy", {}).get("python_version")
    found = []
    ruff_needs = "py" + version.replace(".", "")
    if target != ruff_needs:
        found.append(
            f'{PYPROJECT}: [tool.ruff] target-version is "{target}": set it to "{ruff_needs}", the '
            "supported Python (spec: python-pin)."
        )
    if mypy != version:
        found.append(
            f'{PYPROJECT}: [tool.mypy] python_version is "{mypy}": set it to "{version}", the '
            "supported Python (spec: python-pin)."
        )
    return found


def _pinned_files(root: Path) -> list[Path]:
    """Every file whose `uv run --no-project` must name the supported Python."""
    files = sorted((root / WORKFLOWS).glob("*.yml"))
    files += sorted(path for path in (root / HOOKS).glob("*") if path.is_file())
    if (root / SETTINGS).is_file():
        files.append(root / SETTINGS)
    return files


def _lines(path: Path) -> Iterator[tuple[int, str]]:
    """Each line that isn't a comment, numbered from 1."""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.lstrip().startswith("#"):
            yield number, line


def _pin_problems(root: Path, path: Path, version: str) -> list[str]:
    where = path.relative_to(root).as_posix()
    found = []
    for number, line in _lines(path):
        pins = _PYTHON_FLAG.findall(line)
        for pin in pins:
            if pin != version:
                found.append(
                    f"{where}:{number}: names --python {pin}: set it to --python {version}, the "
                    f"supported Python ({PYPROJECT}'s requires-python; spec: python-pin)."
                )
        if _UV_NO_PROJECT.search(line) and not pins:
            found.append(
                f"{where}:{number}: runs `uv run --no-project` without naming a Python: add "
                f"--python {version}, so it runs on the supported Python whatever else is "
                "installed (spec: python-pin)."
            )
    return found


def _workflow_problems(root: Path, path: Path, version: str, matrix: list[str]) -> list[str]:
    where = path.relative_to(root).as_posix()
    found = []
    for number, line in _lines(path):
        if _UV_NO_PROJECT.search(line) and "--no-config" not in line:
            found.append(
                f"{where}:{number}: runs `uv run --no-project` without --no-config: add it, so uv "
                "reads no uv.toml from the checkout, which a pull request could add "
                "(spec: python-pin)."
            )
        if _BARE_PYTHON3.search(line):
            found.append(
                f"{where}:{number}: runs the runner's own python3: set up uv earlier in the job "
                f"and run it with `uv run --no-config --no-project --python {version}` "
                "(spec: python-pin)."
            )
        pin = _SETUP_PIN.match(line)
        if pin and not pin[1].startswith("${{") and pin[1] not in matrix:
            found.append(
                f'{where}:{number}: setup-uv names python-version "{pin[1]}": name one the '
                f"guard's tests' matrix names, {' or '.join(matrix)} ({RULE}; spec: python-pin)."
            )
    return found


def _matrix(root: Path, version: str) -> tuple[list[str], list[str]]:
    """The guard's tests' matrix's problems, and the versions a setup-uv step may name: the
    matrix's when it's one of the two allowed, else the supported Python alone, so a stale
    version isn't let through by the matrix that kept it."""
    alone = [version]
    transition = [version, _next(version)]
    wanted = f"{_listed(alone)}, or {_listed(transition)} during a transition"
    lines = [
        (number, match[1])
        for number, line in _lines(root / CI)
        if (match := _MATRIX.match(line)) is not None
    ]
    if len(lines) != 1:
        return [
            f"{CI} has {len(lines)} 'python: [...]' lines: keep exactly one, the guard's tests' "
            f"matrix, naming {wanted} ({RULE}; spec: python-pin)."
        ], alone
    number, entries = lines[0]
    named = _ENTRY.findall(entries)
    written = [entry for entry in entries.split(",") if entry.strip()]
    if named in (alone, transition) and len(written) == len(named):
        return [], named
    return [
        f"{CI}:{number}: the guard's tests' matrix is [{entries}]: it must be {wanted}, the "
        f"supported Python and, during a transition, the next ({RULE}; spec: python-pin)."
    ], alone


def _listed(versions: list[str]) -> str:
    return "[" + ", ".join(f'"{v}"' for v in versions) + "]"


if __name__ == "__main__":
    import sys

    issues = problems(Path(__file__).resolve().parent.parent)
    for issue in issues:
        print(issue, file=sys.stderr)
    sys.exit(1 if issues else 0)
