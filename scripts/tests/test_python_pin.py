"""Every place this repository's scripts and the scripts it delivers run names the supported Python,
from pyproject.toml's requires-python (spec: python-pin; pin-script-python design D5)."""

from pathlib import Path

import pytest
from conftest import REPO

import python_pin

PYPROJECT = """\
[project]
requires-python = ">=3.14"

[tool.ruff]
target-version = "py314"

[tool.mypy]
python_version = "3.14"
"""

CI = """\
jobs:
  check:
    steps:
      - uses: astral-sh/setup-uv@v1
        with:
          python-version: "3.15"
  guard-tests:
    strategy:
      matrix:
        # python: ["3.12"] in a comment is not the matrix
        python: ["3.14", "3.15"]
    steps:
      - uses: astral-sh/setup-uv@v1
        with:
          python-version: ${{ matrix.python }}
      - run: uv run --no-config --no-project --python 3.14 scripts/queue_passed.py
"""

HOOK = """\
#!/bin/sh
# uv run --no-project python, in a comment, isn't a call
exec uv run --quiet --no-project --python 3.14 python "$ROOT/scripts/guard.py" pre-commit
"""

SETTINGS = '{"command": "uv run --quiet --no-project --python 3.14 python guard.py"}\n'


def tree(tmp_path: Path) -> Path:
    """A repository shaped like this one, with every pin agreeing."""
    contents = {
        "pyproject.toml": PYPROJECT,
        ".github/workflows/ci.yml": CI,
        ".githooks/pre-commit": HOOK,
        ".claude/settings.json": SETTINGS,
    }
    for name, text in contents.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return root


def test_this_repository_names_the_supported_python_everywhere() -> None:
    assert python_pin.problems(REPO) == []


def test_the_supported_python_is_requires_pythons_lower_bound() -> None:
    assert python_pin.supported(REPO) == "3.14"


def test_a_tree_whose_pins_all_agree_has_no_problems(tmp_path: Path) -> None:
    assert python_pin.problems(tree(tmp_path)) == []


@pytest.mark.parametrize("bound", [">=3.14,<3.16", "~=3.14", ">=3.14.1", "3.14"])
def test_a_bound_of_another_form_is_the_only_problem(tmp_path: Path, bound: str) -> None:
    root = write(tree(tmp_path), "pyproject.toml", PYPROJECT.replace(">=3.14", bound))
    [problem] = python_pin.problems(root)
    assert f'requires-python = "{bound}"' in problem
    assert '">=3.X"' in problem


def test_no_requires_python_is_a_problem(tmp_path: Path) -> None:
    text = PYPROJECT.replace('requires-python = ">=3.14"\n', "")
    [problem] = python_pin.problems(write(tree(tmp_path), "pyproject.toml", text))
    assert 'requires-python = "None"' in problem


def test_ruff_and_mypy_must_target_the_supported_python(tmp_path: Path) -> None:
    text = PYPROJECT.replace('"py314"', '"py312"').replace(
        'python_version = "3.14"', 'python_version = "3.12"'
    )
    problems = python_pin.problems(write(tree(tmp_path), "pyproject.toml", text))
    assert problems == [
        'pyproject.toml: [tool.ruff] target-version is "py312": set it to "py314", the supported '
        "Python (spec: python-pin).",
        'pyproject.toml: [tool.mypy] python_version is "3.12": set it to "3.14", the supported '
        "Python (spec: python-pin).",
    ]


def test_a_hook_left_behind_when_the_version_moves_is_named_with_its_line(tmp_path: Path) -> None:
    root = tree(tmp_path)
    write(root, "pyproject.toml", PYPROJECT.replace("3.14", "3.15").replace("py314", "py315"))
    write(
        root,
        ".github/workflows/ci.yml",
        CI.replace('"3.14", "3.15"', '"3.15", "3.16"').replace("3.14", "3.15"),
    )
    write(root, ".claude/settings.json", SETTINGS.replace("3.14", "3.15"))
    [problem] = python_pin.problems(root)
    assert problem.startswith(
        ".githooks/pre-commit:3: names --python 3.14: set it to --python 3.15"
    )


@pytest.mark.parametrize(
    ("name", "text"),
    [
        (
            ".githooks/pre-push",
            'exec uv run --quiet --no-project python scripts/guard.py pre-push "$@"\n',
        ),
        (".claude/settings.json", '{"command": "uv run --quiet --no-project python guard.py"}\n'),
        (
            ".github/workflows/tofu.yml",
            "      - run: uv run --no-config --no-project scripts/oob.py\n",
        ),
    ],
)
def test_a_uv_run_without_a_project_must_name_a_python(
    tmp_path: Path, name: str, text: str
) -> None:
    [problem] = python_pin.problems(write(tree(tmp_path), name, text))
    assert problem.startswith(
        f"{name}:1: runs `uv run --no-project` without naming a Python: add --python 3.14"
    )


def test_a_python_given_with_an_equals_sign_counts(tmp_path: Path) -> None:
    text = "      - run: uv run --no-config --no-project --python=3.12 scripts/oob.py\n"
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/x.yml", text))
    assert problem.startswith(".github/workflows/x.yml:1: names --python 3.12")


@pytest.mark.parametrize(
    "line",
    [
        "        run: python3 scripts/plan_needed.py",
        "        shell: python3 {0}",
        "          git diff --name-only | python3 scripts/plan_needed.py",
        "            run_contained python3 scripts/mutation_pr.py run",
    ],
)
def test_a_workflow_running_the_runners_python3_is_a_problem(tmp_path: Path, line: str) -> None:
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/x.yml", line + "\n"))
    assert problem == (
        ".github/workflows/x.yml:1: runs the runner's own python3: set up uv earlier in the job "
        "and run it with `uv run --no-config --no-project --python 3.14` (spec: python-pin)."
    )


@pytest.mark.parametrize(
    "line",
    [
        "        # python3 in a comment",
        "        run: ls /usr/bin/python3.14",
        "        run: echo mypython3x",
    ],
)
def test_python3_that_runs_nothing_isnt_a_problem(tmp_path: Path, line: str) -> None:
    assert python_pin.problems(write(tree(tmp_path), ".github/workflows/x.yml", line + "\n")) == []


@pytest.mark.parametrize("version", ["3.12", "3.13", "3.16"])
def test_a_setup_uv_pin_outside_the_supported_pair_is_a_problem(
    tmp_path: Path, version: str
) -> None:
    text = f'        with:\n          python-version: "{version}"\n'
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/x.yml", text))
    assert problem == (
        f'.github/workflows/x.yml:2: setup-uv names python-version "{version}": name one of the '
        "supported pair, 3.14 or 3.15 (spec: python-pin)."
    )


@pytest.mark.parametrize(
    "matrix",
    [
        '["3.13", "3.14"]',
        '["3.14"]',
        '["3.14", "3.15", "3.16"]',
        '["3.15", "3.14"]',
        '["3.14", 3.15]',
    ],
)
def test_the_matrix_must_be_the_supported_pair(tmp_path: Path, matrix: str) -> None:
    text = CI.replace('python: ["3.14", "3.15"]', f"python: {matrix}")
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/ci.yml", text))
    assert problem.startswith(
        f".github/workflows/ci.yml:11: the guard's tests' matrix is [{matrix[1:-1]}]"
    )
    assert 'it must be ["3.14", "3.15"]' in problem


def test_there_must_be_exactly_one_matrix(tmp_path: Path) -> None:
    text = CI.replace('        python: ["3.14", "3.15"]\n', "")
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/ci.yml", text))
    assert problem.startswith(".github/workflows/ci.yml has 0 'python: [...]' lines")


def test_a_workflow_uv_run_without_no_config_is_a_problem(tmp_path: Path) -> None:
    text = "      - run: uv run --no-project --python 3.14 scripts/oob.py\n"
    [problem] = python_pin.problems(write(tree(tmp_path), ".github/workflows/x.yml", text))
    assert problem.startswith(
        ".github/workflows/x.yml:1: runs `uv run --no-project` without --no-config: add it"
    )


def test_a_hook_or_settings_call_without_no_config_isnt_a_problem(tmp_path: Path) -> None:
    """Only a workflow, in a pull request's checkout, must ignore uv's configuration files."""
    root = tree(tmp_path)
    write(
        root, ".githooks/pre-push", "exec uv run --quiet --no-project --python 3.14 python g.py\n"
    )
    write(
        root, ".claude/settings.json", '{"command": "uv run --no-project --python 3.14 python g"}\n'
    )
    assert python_pin.problems(root) == []


def test_the_repositorys_hooks_keep_the_contributors_uv_config() -> None:
    """A hook runs on the contributor's machine, whose uv settings (a mirror, an index) it
    honours, on the supported Python (design D3a)."""
    files = [*sorted((REPO / ".githooks").iterdir()), REPO / ".claude" / "settings.json"]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "--no-project --python 3.14 python" in text, path
        assert "--no-config" not in text, path
