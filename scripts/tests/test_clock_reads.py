"""Every read of the wall clock in scripts/ is listed with how its tests control it (spec:
quality-gates; pin-test-clock design D2).

A test that writes a literal date which the code compares with the real clock passes until the
date ages past the code's window, then fails on main for every change: #614's harvest test did on
2026-12-19. A new read fails here until it's listed, so its tests get that thought first.
"""

import ast
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]

PASSED_IN = "takes `now`, and reads the clock only when none is passed: its tests pass one"
RELATIVE = (
    "reads today with no way to pass it in (a delivered file): its tests write their fill dates "
    "relative to today (#614)"
)
STAMP = "stamps a record with the time; nothing measures an age from it"

CLOCK_READS = {
    ("auto_merge_requeue.py", "requeue"): PASSED_IN,
    ("dependabot_issues.py", "run"): PASSED_IN,
    ("guard_claude.py", "_use_override"): STAMP,
    ("guard_claude.py", "grant_override"): STAMP,
    ("mutation_run.py", "harvest"): RELATIVE,
    ("mutation_run.py", "state_run"): RELATIVE,
    ("runner_capacity.py", "legs"): PASSED_IN,
    ("runner_capacity.py", "rerun"): PASSED_IN,
    ("runner_capacity_sweep.py", "main"): PASSED_IN,
    ("watch_schedules.py", "run"): PASSED_IN,
}
"""(file in scripts/, enclosing function) -> how the tests keep their dates from ageing."""

METHODS = {"now", "utcnow", "today"}
"""What reads the wall clock on `datetime.datetime` and `datetime.date`. `time.time` and
`time.monotonic` aren't counted: the scripts use them to time waits, never a date's age."""


class _Finder(ast.NodeVisitor):
    def __init__(self) -> None:
        self.modules: set[str] = set()  # names bound to the datetime module
        self.classes: set[str] = set()  # names bound to datetime.datetime or datetime.date
        self.stack: list[str] = []
        self.found: list[tuple[str, int]] = []

    def visit_Import(self, node: ast.Import) -> None:
        self.modules |= {a.asname or a.name for a in node.names if a.name == "datetime"}

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module == "datetime":
            wanted = {"datetime", "date"}
            self.classes |= {a.asname or a.name for a in node.names if a.name in wanted}

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.within(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.within(node)

    def within(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in METHODS and self._clock(func.value):
            self.found.append((self.stack[-1] if self.stack else "<module>", node.lineno))
        self.generic_visit(node)

    def _clock(self, value: ast.expr) -> bool:
        if isinstance(value, ast.Name):
            return value.id in self.classes
        return (
            isinstance(value, ast.Attribute)
            and value.attr in {"datetime", "date"}
            and isinstance(value.value, ast.Name)
            and value.value.id in self.modules
        )


def clock_reads(source: str) -> list[tuple[str, int]]:
    """(enclosing function, line) of each wall-clock read in `source`.

    Imports are read wherever they are before the calls they bind, as the scripts write them at
    the top."""
    tree = ast.parse(source)
    finder = _Finder()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            finder.visit(node)
    finder.visit(tree)
    return finder.found


def unlisted(found: dict[str, list[tuple[str, int]]]) -> list[str]:
    """A problem for each read not in CLOCK_READS, and each entry with no read."""
    problems = [
        f"scripts/{name}:{line} reads the wall clock in {function}(), which "
        "scripts/tests/test_clock_reads.py doesn't list. Pass the clock in (a `now` or `today` "
        "parameter its tests set), or write its tests' dates relative to today, then list it in "
        "CLOCK_READS with which"
        for name, reads in sorted(found.items())
        for function, line in reads
        if (name, function) not in CLOCK_READS
    ]
    seen = {(name, function) for name, reads in found.items() for function, _ in reads}
    problems += [
        f"CLOCK_READS lists scripts/{name}'s {function}(), which no longer reads the wall clock: "
        "remove the entry"
        for name, function in sorted(CLOCK_READS)
        if (name, function) not in seen
    ]
    return problems


def scripts_reads() -> dict[str, list[tuple[str, int]]]:
    return {
        path.name: reads
        for path in sorted(SCRIPTS.glob("*.py"))
        if (reads := clock_reads(path.read_text(encoding="utf-8")))
    }


def test_every_wall_clock_read_in_the_scripts_is_listed_with_how_its_tests_control_it() -> None:
    assert unlisted(scripts_reads()) == []


def test_an_unlisted_read_fails_naming_its_file_and_function() -> None:
    found = scripts_reads()
    found["new_script.py"] = [("deadline", 12)]
    assert unlisted(found) == [
        "scripts/new_script.py:12 reads the wall clock in deadline(), which "
        "scripts/tests/test_clock_reads.py doesn't list. Pass the clock in (a `now` or `today` "
        "parameter its tests set), or write its tests' dates relative to today, then list it in "
        "CLOCK_READS with which"
    ]


def test_a_listed_read_that_is_gone_fails_naming_the_entry() -> None:
    found = scripts_reads()
    found["mutation_run.py"] = [r for r in found["mutation_run.py"] if r[0] != "harvest"]
    assert unlisted(found) == [
        "CLOCK_READS lists scripts/mutation_run.py's harvest(), which no longer reads the wall "
        "clock: remove the entry"
    ]


def test_each_way_the_scripts_spell_a_clock_read_is_found() -> None:
    source = """
import datetime
import datetime as dtm
from datetime import UTC, date, datetime as dt


def a():
    return datetime.datetime.now(datetime.UTC)


def b():
    return dtm.date.today()


def c():
    return dt.utcnow(), date.today()


x = dt.now(UTC)
"""
    assert clock_reads(source) == [("a", 8), ("b", 12), ("c", 16), ("c", 16), ("<module>", 19)]


def test_what_isnt_the_wall_clock_isnt_counted() -> None:
    source = """
import time
from datetime import timedelta


def wait(now=time.monotonic):
    return now(), time.time(), timedelta(days=1), something.now(), date.today()
"""
    assert clock_reads(source) == []
