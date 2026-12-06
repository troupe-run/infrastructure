"""A pull request's unit whose changed functions have no mutants has nothing to mutate (#496,
mutation-no-mutants design D1-D5). mutmut itself is faked, as in test_mutation_unreached.py: what a
fake writes into mutants/ is what real mutmut 3.8.1 wrote in the change's task 1.1."""

import json
from pathlib import Path

import pytest
from test_mutation_run import SETTINGS_THREE, Recorder

import mutation_run as run
import mutation_settings as ms

pytestmark = pytest.mark.mutation

FILTERED = (
    "AssertionError: Filtered for specific mutants, but nothing matches",
    "",
    "Filter: ('a.x_f__mutmut_*',)",
)
"""mutmut 3.8.1's last lines when nothing matches, as troupe#677's job log printed them."""


@pytest.fixture(autouse=True)
def three_repositories(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run, "SETTINGS", SETTINGS_THREE)


def package(root: Path, name: str) -> ms.Unit:
    (root / "packages" / name / "src").mkdir(parents=True)
    (root / "packages" / name / "src" / f"{name}.py").write_text(
        "def f():\n    return None\n\ndef g(a):\n    return a + 1\n", encoding="utf-8"
    )
    return ms.Unit(name, f"packages/{name}/src", f"packages/{name}/tests", "unit")


class Filtering(Recorder):
    """mutmut for unit a: it generates `names` into a's .meta (or writes `meta` as the file's text),
    writes its stats file when `stats`, says `said`, and exits `code`. Unit b runs as usual, one
    mutant killed."""

    def __init__(
        self,
        code: int = 1,
        *,
        names: tuple[str, ...] = ("a.x_g__mutmut_1", "a.x_g__mutmut_2"),
        stats: bool = True,
        said: tuple[str, ...] = FILTERED,
        meta: str | None = None,
    ) -> None:
        super().__init__()
        self.stop_code, self.names, self.stats, self.said, self.meta = (
            code,
            names,
            stats,
            said,
            meta,
        )

    def __call__(
        self,
        command: list[str],
        cwd: Path,
        timeout: float,
        *,
        tail: list[str] | None = None,
        **_: object,
    ) -> int:
        super().__call__(command, cwd, timeout)
        name = cwd.name
        meta = cwd / "mutants" / "src" / f"{name}.py.meta"
        meta.parent.mkdir(parents=True, exist_ok=True)
        if name == "a":
            if self.meta is not None:
                meta.write_text(self.meta, encoding="utf-8")
            else:
                codes = dict.fromkeys(self.names)
                meta.write_text(json.dumps({"exit_code_by_key": codes}), encoding="utf-8")
            if self.stats:
                (cwd / "mutants" / "mutmut-stats.json").write_text("{}", encoding="utf-8")
            if tail is not None:
                tail += ["    done", *self.said]
            return self.stop_code
        meta.write_text(json.dumps({"exit_code_by_key": {"b.x_g__mutmut_1": 1}}), encoding="utf-8")
        return 0


ONLY = {"a": ["a.x_f__mutmut_*"], "b": ["b.x_g__mutmut_*"]}


def two_units(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    run_: Filtering,
    only: dict[str, list[str]] | None = ONLY,
) -> object:
    monkeypatch.setattr(run, "mutmut_bin", lambda: "mutmut")
    monkeypatch.setattr(run, "shown", lambda *_: {})
    repository = ms.Repository(
        "troupe", "mutmut", units=(package(tmp_path, "a"), package(tmp_path, "b"))
    )
    return run.collect(
        repository, tmp_path, ms.load_settings(SETTINGS_THREE.read_text()), only, run_
    )


# D1, D4, D5: recognised from mutmut's files; no modules, and the run goes on


def test_a_unit_whose_globs_match_no_generated_mutant_has_no_modules_and_the_run_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    modules = two_units(tmp_path, monkeypatch, Filtering())
    assert isinstance(modules, dict)
    assert set(modules) == {"b"}
    assert (modules["b"].finished, modules["b"].killed) == (True, 1)
    assert (
        "mutation_run: a: no mutant mutmut generated matches the changed functions "
        "(a.x_f__mutmut_*); nothing to mutate there" in capsys.readouterr().out
    )


def test_it_doesnt_depend_on_what_mutmut_says(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    modules = two_units(tmp_path, monkeypatch, Filtering(said=("Nothing to do: reworded",)))
    assert isinstance(modules, dict)
    assert set(modules) == {"b"}


def test_the_unit_is_left_as_a_unit_that_ran_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The cleanup in run_mutmut's finally still runs: unit a's directory holds what unit b's,
    which ran as usual, does, with no link or plugin file left behind."""
    two_units(tmp_path, monkeypatch, Filtering())
    a, b = tmp_path / "packages" / "a", tmp_path / "packages" / "b"
    assert sorted(p.name for p in a.iterdir()) == sorted(p.name for p in b.iterdir())
    assert not (a / f"{run.PLUGIN_COPY}.py").exists()
    assert not (a / f"{run.PLUGIN_COPY}.json").exists()
    assert [p.name for p in a.iterdir() if p.is_symlink()] == []


# mutmut's own rule for a match: an exact name, or an fnmatch glob


@pytest.mark.parametrize(
    "glob",
    [
        "a.x_g__mutmut_*",  # a glob, as mutation_pr.plan writes them
        "a.x_g__mutmut_2",  # an exact name
        "a.x_g__mutmut_[12]",  # fnmatch's own syntax
    ],
)
def test_a_glob_that_matches_a_generated_mutant_by_mutmuts_rule_is_still_a_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, glob: str
) -> None:
    with pytest.raises(run.RunError, match=r"mutmut failed for a \(exit 1\)"):
        two_units(tmp_path, monkeypatch, Filtering(), {"a": ["a.x_f__mutmut_*", glob]})


def test_a_class_methods_name_matches_its_glob(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sep = "\u01c1"  # mutmut 3's separator between a class and its method
    name = f"a.x{sep}Files{sep}url__mutmut_1"
    with pytest.raises(run.RunError, match=r"mutmut failed for a \(exit 1\)"):
        two_units(
            tmp_path,
            monkeypatch,
            Filtering(names=(name,)),
            {"a": [f"a.x{sep}Files{sep}url__mutmut_*"]},
        )


def test_matches_are_case_sensitive_on_every_os(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """mutmut matches with fnmatch.fnmatch, which folds case only on Windows; the job runs on Linux,
    so a glob differing only in case matches nothing there, and does here too."""
    modules = two_units(
        tmp_path, monkeypatch, Filtering(names=("a.x_G__mutmut_1",)), {"a": ["a.x_g__mutmut_*"]}
    )
    assert modules == {}


# D2: anything else is still a failed run


@pytest.mark.parametrize(
    ("run_", "only"),
    [
        (Filtering(stats=False), ONLY),  # it stopped in generation or the stats pass
        (Filtering(code=2), ONLY),  # another exit code
        (Filtering(code=-9), ONLY),  # killed
        (Filtering(), None),  # a scheduled run, given no names
    ],
)
def test_any_other_failure_still_fails_the_run_naming_the_unit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    run_: Filtering,
    only: dict[str, list[str]] | None,
) -> None:
    with pytest.raises(run.RunError, match=rf"mutmut failed for a \(exit {run_.stop_code}\)"):
        two_units(tmp_path, monkeypatch, run_, only)


def test_the_case_on_a_run_that_succeeded_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    modules = two_units(tmp_path, monkeypatch, Filtering(code=0))
    assert isinstance(modules, dict)
    assert set(modules) == {"a", "b"}


# D3: a file mutmut wrote that can't be read is an error, never "no names"


@pytest.mark.parametrize(
    "meta",
    [
        "not json",
        json.dumps({"hash_by_function_name": {}}),  # no exit_code_by_key
        json.dumps({"exit_code_by_key": ["a.x_g__mutmut_1"]}),  # not an object
        json.dumps([]),  # not an object at all
    ],
)
def test_an_unreadable_meta_fails_naming_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, meta: str
) -> None:
    with pytest.raises(run.RunError, match=r"a\.py\.meta"):
        two_units(tmp_path, monkeypatch, Filtering(meta=meta))


def test_the_no_test_case_stop_is_never_read_as_nothing_to_mutate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """mutmut's "could not find any test case" stop exits in its stats pass, so it leaves no stats
    file: the unit is judged with every mutant reached by no test (#399), not dropped."""
    from test_mutation_unreached import STOP

    modules = two_units(tmp_path, monkeypatch, Filtering(stats=False, said=(STOP,)))
    assert isinstance(modules, dict)
    assert set(modules) == {"a", "b"}
    assert modules["a"].no_tests == 2
