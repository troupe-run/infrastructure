"""infrastructure's unprotected list, checked against the repository (spec: auto-merge-protected,
"The unprotected list is checked against the repository"; merge-app-tests-and-scripts design D5;
#587).

Each check reads the facts from a tree, not from a hand-kept list: what tofu/guard_delivery.tf
delivers, what the workflows run, what the protected scripts import, and docs/protected-scripts.md's
table. Each is run on the committed tree, and on a small tree where its fact is broken, so a check
that could never fail would show.
"""

import ast
import re
from pathlib import Path

import pytest

import auto_merge as am
import tofu_text
from quality_gates import excluded

pytestmark = [pytest.mark.auto_merge, pytest.mark.tofu, pytest.mark.docs]

REPO = Path(__file__).resolve().parents[2]
INFRASTRUCTURE = am.read_config(REPO).repositories["infrastructure"]
DOC = "docs/protected-scripts.md"
ROW = re.compile(r"^\| `(?P<name>[^`]+)` \| (?P<protected>yes|no) \| (?P<reason>.+) \|$", re.M)
WORKFLOW_SCRIPT = re.compile(r"\bscripts/([\w.-]+)")


def script_files(root: Path) -> list[str]:
    """Every file under `scripts/`, relative to the root, leaving out caches."""
    return sorted(
        path.relative_to(root).as_posix()
        for path in (root / "scripts").rglob("*")
        if path.is_file()
        and not any(part.startswith(".") or part == "__pycache__" for part in path.parts)
    )


def unprotected_files(root: Path, rules: am.Rules) -> list[str]:
    return [path for path in script_files(root) if not rules.is_protected(path)]


def lifted(rules: am.Rules, path: str) -> bool:
    """Whether the `unprotected` list is what leaves `path` unprotected."""
    return not rules.is_protected(path) and am.Rules(
        **{**rules.__dict__, "unprotected": ()}
    ).is_protected(path)


def delivered_and_unprotected(root: Path, rules: am.Rules) -> list[str]:
    """Every file guard_delivery.tf delivers that auto-merge doesn't protect here, its source,
    whether the `unprotected` list lifts it or no entry ever named it (#587: what's delivered stays
    protected)."""
    text = (root / "tofu" / "guard_delivery.tf").read_text(encoding="utf-8")
    return sorted(path for path in tofu_text.delivered_files(text) if not rules.is_protected(path))


def without_comments(text: str) -> str:
    """A workflow's text without its YAML and shell comments, which name scripts they don't run."""
    return re.sub(r"(?m)(^|\s)#.*$", r"\1", text)


def run_by_a_workflow_and_unprotected(root: Path, rules: am.Rules) -> list[str]:
    found = []
    for workflow in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        for name in WORKFLOW_SCRIPT.findall(without_comments(workflow.read_text("utf-8"))):
            path = f"scripts/{name}"
            if (root / path).is_file() and not rules.is_protected(path):
                found.append(f"{path} (run by .github/workflows/{workflow.name})")
    return sorted(set(found))


def imported_by_a_protected_script(root: Path, rules: am.Rules) -> list[str]:
    modules = {path.stem: path for path in (root / "scripts").glob("*.py")}
    found = []
    for name, path in sorted(modules.items()):
        if not rules.is_protected(f"scripts/{path.name}"):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imported = [node.module.split(".")[0]]
            else:
                continue
            for module in imported:
                target = modules.get(module)
                if target is not None and not rules.is_protected(f"scripts/{target.name}"):
                    found.append(f"scripts/{target.name} (imported by scripts/{name}.py)")
    return sorted(set(found))


def entries_that_lift_nothing(root: Path, rules: am.Rules) -> list[str]:
    files = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    nothing = am.Rules(**{**rules.__dict__, "unprotected": ()})
    return [
        entry
        for entry in rules.unprotected
        if not any(
            excluded(path, (entry,)) and nothing.is_protected(path) and not rules.is_protected(path)
            for path in files
        )
    ]


def doc_disagreements(root: Path, rules: am.Rules) -> list[str]:
    """Rows missing, rows for files that don't exist, and rows whose yes/no isn't the rule's."""
    rows = {
        m["name"]: m["protected"] == "yes" for m in ROW.finditer((root / DOC).read_text("utf-8"))
    }
    files = script_files(root)
    tops = {path.removeprefix("scripts/") for path in files if path.count("/") == 1}
    tests = [path for path in files if path.startswith("scripts/tests/")]
    expected = tops | ({"tests/"} if tests else set())
    problems = [f"{name}: no row in {DOC}" for name in sorted(expected - set(rows))]
    problems += [
        f"{name}: a row for a file that doesn't exist" for name in sorted(set(rows) - expected)
    ]
    for name, protected in sorted(rows.items()):
        covered = tests if name == "tests/" else [f"scripts/{name}"]
        for path in covered:
            if (root / path).is_file() and rules.is_protected(path) != protected:
                problems.append(
                    f"{path}: the doc says {'yes' if protected else 'no'}, the rule disagrees"
                )
    return problems


# --- The committed tree ---------------------------------------------------------------------------


def test_the_committed_unprotected_files_are_the_tests_and_five_others() -> None:
    lifted = unprotected_files(REPO, INFRASTRUCTURE)
    assert [p for p in lifted if not p.startswith("scripts/tests/")] == [
        "scripts/claude_settings.py",
        "scripts/dependabot_config.py",
        "scripts/generated_files.py",
        "scripts/mutation_locator_check.py",
        "scripts/watched-schedules.json",
    ]


def test_no_delivered_file_is_unprotected() -> None:
    assert delivered_and_unprotected(REPO, INFRASTRUCTURE) == []


def test_no_workflow_runs_an_unprotected_script() -> None:
    assert run_by_a_workflow_and_unprotected(REPO, INFRASTRUCTURE) == []


def test_no_protected_script_imports_an_unprotected_one() -> None:
    assert imported_by_a_protected_script(REPO, INFRASTRUCTURE) == []


def test_every_unprotected_entry_lifts_a_file() -> None:
    assert entries_that_lift_nothing(REPO, INFRASTRUCTURE) == []


def test_the_doc_has_a_row_for_every_script_and_agrees_with_the_rule() -> None:
    assert doc_disagreements(REPO, INFRASTRUCTURE) == []


# --- Each check fails when its fact breaks --------------------------------------------------------


def tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


DELIVERY = 'guard_files = toset([\n  "{a}",\n])\nmutation_report_files = toset([\n  "{b}",\n])\n'


def test_a_delivered_file_no_entry_names_is_named(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {"tofu/guard_delivery.tf": DELIVERY.format(a=".agents/new/SKILL.md", b="scripts/guard.py")},
    )
    assert delivered_and_unprotected(root, INFRASTRUCTURE) == [".agents/new/SKILL.md"]


def test_a_delivered_unprotected_script_is_named(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {
            "tofu/guard_delivery.tf": DELIVERY.format(
                a="scripts/guard.py", b="scripts/generated_files.py"
            )
        },
    )
    assert delivered_and_unprotected(root, INFRASTRUCTURE) == ["scripts/generated_files.py"]


def test_a_workflow_comment_naming_an_unprotected_script_isnt_running_it(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {
            ".github/workflows/x.yml": (
                "# see scripts/generated_files.py\nrun: x  # scripts/generated_files.py\n"
            ),
            "scripts/generated_files.py": "",
        },
    )
    assert run_by_a_workflow_and_unprotected(root, INFRASTRUCTURE) == []


def test_a_workflow_running_an_unprotected_script_is_named(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {
            ".github/workflows/x.yml": "run: uv run scripts/generated_files.py\n",
            "scripts/generated_files.py": "",
        },
    )
    assert run_by_a_workflow_and_unprotected(root, INFRASTRUCTURE) == [
        "scripts/generated_files.py (run by .github/workflows/x.yml)"
    ]


@pytest.mark.parametrize(
    "source", ["import claude_settings\n", "def f():\n    from claude_settings import main\n"]
)
def test_a_protected_script_importing_an_unprotected_one_is_named(
    tmp_path: Path, source: str
) -> None:
    root = tree(tmp_path, {"scripts/check.py": source, "scripts/claude_settings.py": ""})
    assert imported_by_a_protected_script(root, INFRASTRUCTURE) == [
        "scripts/claude_settings.py (imported by scripts/check.py)"
    ]


def test_an_unprotected_script_importing_a_protected_one_is_fine(tmp_path: Path) -> None:
    root = tree(
        tmp_path, {"scripts/claude_settings.py": "import tofu_text\n", "scripts/tofu_text.py": ""}
    )
    assert imported_by_a_protected_script(root, INFRASTRUCTURE) == []


def test_an_entry_that_lifts_nothing_is_named(tmp_path: Path) -> None:
    root = tree(tmp_path, {"scripts/claude_settings.py": ""})
    assert "scripts/dependabot_config.py" in entries_that_lift_nothing(root, INFRASTRUCTURE)
    assert "scripts/claude_settings.py" not in entries_that_lift_nothing(root, INFRASTRUCTURE)


def doc(rows: str) -> str:
    return "| File | Protected | Reason |\n|---|---|---|\n" + rows


def test_a_script_with_no_row_is_named(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {
            DOC: doc("| `guard.py` | yes | delivered |\n"),
            "scripts/guard.py": "",
            "scripts/new_helper.py": "",
        },
    )
    assert doc_disagreements(root, INFRASTRUCTURE) == [f"new_helper.py: no row in {DOC}"]


def test_a_row_for_a_missing_file_is_named(tmp_path: Path) -> None:
    root = tree(tmp_path, {DOC: doc("| `gone.py` | yes | delivered |\n")})
    assert doc_disagreements(root, INFRASTRUCTURE) == [
        "gone.py: a row for a file that doesn't exist"
    ]


@pytest.mark.parametrize(
    ("row", "path"),
    [
        ("| `auto_merge.py` | no | wrong |\n", "scripts/auto_merge.py"),
        ("| `claude_settings.py` | yes | wrong |\n", "scripts/claude_settings.py"),
        ("| `tests/` | yes | wrong |\n", "scripts/tests/test_x.py"),
    ],
)
def test_a_row_that_disagrees_with_the_rule_is_named(tmp_path: Path, row: str, path: str) -> None:
    root = tree(tmp_path, {DOC: doc(row), path: ""})
    assert doc_disagreements(root, INFRASTRUCTURE) == [
        f"{path}: the doc says {'no' if '| no |' in row else 'yes'}, the rule disagrees"
    ]
