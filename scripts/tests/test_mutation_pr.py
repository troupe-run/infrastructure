"""A pull request's changed code is mutation tested, and only survivors on changed lines are
reported, as a report that never blocks (spec: mutation-testing; lint-mutation design D9)."""

import json
from pathlib import Path

import pytest

import mutation_pr as pr
import mutation_report as mr
import mutation_settings as ms

pytestmark = pytest.mark.mutation

# The settings as they were with three repositories and both tools (#332 cut the real list to
# troupe), so every tool's code stays tested.
SETTINGS_THREE = Path(__file__).parent / "fixtures" / "mutation" / "settings-three.json"
SETTINGS = ms.load_settings(SETTINGS_THREE.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def three_repositories(monkeypatch: pytest.MonkeyPatch) -> None:
    """main() reads the settings from pr.SETTINGS: give it the same three repositories."""
    monkeypatch.setattr(pr, "SETTINGS", SETTINGS_THREE)


DIFF = """\
diff --git a/scripts/mutation_settings.py b/scripts/mutation_settings.py
--- a/scripts/mutation_settings.py
+++ b/scripts/mutation_settings.py
@@ -80,0 +81,2 @@ def closed(
+    if not keys:
+        raise SettingsError("no keys")
@@ -100 +102 @@ def number(
-    return float(value)
+    return float(value) + 0
diff --git a/old.py b/old.py
deleted file mode 100644
--- a/old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-a = 1
-b = 2
"""


def test_the_diff_gives_each_files_added_and_changed_lines() -> None:
    assert pr.changed_lines(DIFF) == {"scripts/mutation_settings.py": {81, 82, 102}}


SOURCE = """\
import os

CONSTANT = 1


def top(a):
    return a + 1


class Store:
    @property
    def size(self):
        return 2

    def other(self):
        return 3
"""


def test_changed_lines_name_the_functions_and_methods_they_fall_in() -> None:
    assert pr.mutmut_functions(SOURCE, {7}) == {"x_top"}
    assert pr.mutmut_functions(SOURCE, {11}) == {"xǁStoreǁsize"}  # the decorator's line
    assert (
        pr.mutmut_functions(SOURCE, {3}) == set()
    )  # module level: mutmut 3 mutates functions only
    assert pr.mutmut_functions(SOURCE, {7, 16}) == {"x_top", "xǁStoreǁother"}


def test_infrastructures_changed_functions_become_mutmut_globs_but_tests_dont() -> None:
    changed = {"scripts/calc.py": {7}, "scripts/tests/test_calc.py": {3}, "README.md": {1}}
    targets = pr.plan(SETTINGS.repositories["infrastructure"], changed, lambda path: SOURCE)
    assert targets == [pr.Target("scripts", ("calc.x_top__mutmut_*",), {"scripts/calc.py": [7]})]


def test_a_troupe_package_names_its_modules_from_its_src() -> None:
    changed = {"packages/troupe-vcs-git/src/troupe_vcs_git/repo.py": {7}}
    targets = pr.plan(SETTINGS.repositories["troupe"], changed, lambda path: SOURCE)
    assert [(t.unit, t.globs) for t in targets] == [
        ("troupe-vcs-git", ("troupe_vcs_git.repo.x_top__mutmut_*",))
    ]


def test_websites_changed_lines_become_stryker_ranges() -> None:
    changed = {"src/lib/site-path.ts": {3, 4, 5, 9}, "src/components/Hero.astro": {2}}
    targets = pr.plan(SETTINGS.repositories["website"], changed, lambda path: "")
    assert targets == [
        pr.Target(
            "stryker",
            ("src/lib/site-path.ts:3-5", "src/lib/site-path.ts:9-9"),
            {"src/lib/site-path.ts": [3, 4, 5, 9]},
        )
    ]


def test_a_pull_request_changing_no_target_plans_nothing() -> None:
    assert (
        pr.plan(SETTINGS.repositories["infrastructure"], {"docs/x.md": {1}}, lambda path: "") == []
    )


def survivor(path: str, line: int) -> mr.Survivor:
    return mr.Survivor(f"m.x_f__mutmut_{line}", path, line, "-a\n+b")


def test_only_survivors_on_changed_lines_are_reported() -> None:
    module = mr.Module(
        5, 3, 0, 0, 0, 0, True, (survivor("a.py", 7), survivor("a.py", 8), survivor("b.py", 7))
    )
    kept = pr.on_changed_lines({"m": module}, {"a.py": [7]})
    assert [(s.path, s.line) for s in kept] == [("a.py", 7)]


HEAD = "abc1234" + "0" * 33
"""The pull request's head a run measured."""
LATER = "def5678" + "0" * 33
"""The pull request's head after a later push."""


def report_fields(**overrides: object) -> dict[str, object]:
    module = mr.Module(5, 1, 0, 0, 0, 0, True, (survivor("a.py", 7),))
    report = mr.Report("infrastructure", "a" * 40, None, {"m": module})
    target = pr.Target("scripts", ("m.x_f__mutmut_*",), {"a.py": [7]})
    fields = pr.pr_report(
        "infrastructure",
        [target],
        report,
        {"plan": 0.1, "mutation": 61.0, "total": 62.0},
        head=HEAD,
    )
    fields.update(overrides)
    return fields


def test_the_comment_lists_the_survivors_says_it_doesnt_block_and_gives_the_runtime() -> None:
    text = pr.comment(pr.load_pr_report(json.dumps(report_fields())))
    assert text.startswith(pr.MARKER + "\n")
    assert "6 mutants on changed code: 5 caught, **1 surviving on changed lines**." in text
    assert "- `a.py:7` `m.x_f__mutmut_7`: `-a / +b`" in text
    assert "doesn't block the merge" in text
    assert "Time: plan 0s, mutation 61s, total 62s" in text


def test_a_pull_request_with_nothing_to_mutate_says_so() -> None:
    fields = pr.pr_report("infrastructure", [], None, {"plan": 0.1, "total": 0.1}, head=HEAD)
    text = pr.comment(pr.load_pr_report(json.dumps(fields)))
    assert "nothing was mutated" in text


def test_a_run_stopped_by_its_budget_says_so() -> None:
    text = pr.comment(pr.load_pr_report(json.dumps(report_fields(finished=False))))
    assert "stopped at its budget" in text


@pytest.mark.parametrize(
    ("overrides", "named"),
    [
        ({"surprise": 1}, "surprise"),
        ({"version": 1}, "version"),
        ({"head": "abc1234"}, "head"),
        ({"head": "A" * 40}, "head"),
        ({"head": None}, "head"),
        ({"nothing": "no"}, "nothing"),
        ({"mutants": -1}, "mutants"),
        ({"timings": {"plan": "fast"}}, "timings"),
        ({"survivors": [{"name": "x"}]}, "survivors"),
    ],
)
def test_a_malformed_pull_request_report_is_refused_naming_the_field(
    overrides: dict[str, object], named: str
) -> None:
    with pytest.raises((ms.SettingsError, mr.ReportError), match=named):
        pr.load_pr_report(json.dumps(report_fields(**overrides)))


def test_the_comment_command_prints_the_comment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report_fields()), encoding="utf-8")
    assert pr.main(["comment", str(path)]) == 0
    assert capsys.readouterr().out.startswith(pr.MARKER)


def test_a_repository_the_settings_dont_list_fails_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        pr.main(
            ["run", "a", "b", str(tmp_path / "r.json"), "--pr-head", HEAD],
            {"GITHUB_REPOSITORY": "troupe-run/.github"},
        )
        == 2
    )
    assert "'.github'" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("path", "glob", "matches"),
    [
        ("src/index.ts", "src/**/*.ts", True),  # **/ is zero directories too, as Stryker reads it
        ("src/lib/site-path.ts", "src/**/*.ts", True),
        ("src/lib/deep/a.ts", "src/**/*.ts", True),
        ("scripts/check.mjs", "scripts/**/*.mjs", True),
        ("src/lib/a.tsx", "src/**/*.ts", False),
        ("tests/unit/a.ts", "src/**/*.ts", False),
        ("src/lib/a.ts", "src/*.ts", False),  # * stays within one directory
    ],
)
def test_globs_match_as_stryker_reads_them(path: str, glob: str, matches: bool) -> None:
    assert pr.glob_match(path, glob) is matches


def test_a_change_to_a_file_directly_under_a_globbed_directory_is_mutated() -> None:
    changed = {"scripts/check.mjs": {4}, "src/route-middleware.ts": {2}}
    [target] = pr.plan(SETTINGS.repositories["website"], changed, lambda path: "")
    assert target.globs == ("scripts/check.mjs:4-4", "src/route-middleware.ts:2-2")


def test_a_backtick_in_a_reports_strings_cant_end_the_code_span() -> None:
    fields = report_fields(
        survivors=[
            {
                "name": "m`@owner`",
                "path": "a`[x](https://example.invalid)`.py",
                "line": 7,
                "change": "-a\n+b`",
                "commit": None,
                "new": False,
            }
        ]
    )
    text = pr.comment(pr.load_pr_report(json.dumps(fields)))
    line = next(line for line in text.splitlines() if line.startswith("- `a"))
    assert line.count("`") == 6, line


# The run, over a scratch repository with mutation_run faked (lint-mutation 6b)


def scratch_repo(tmp_path: Path) -> tuple[Path, str, str]:
    from conftest import git

    repo = tmp_path / "repo"
    (repo / "scripts" / "tests").mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "Test")
    (repo / "scripts" / "calc.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8"
    )
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base", "--author=Test <test@example.invalid>")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    return repo, base, base


def commit_change(repo: Path, path: str, text: str) -> str:
    from conftest import git

    (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "change", "--author=Test <test@example.invalid>")
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def test_a_run_mutates_the_changed_functions_and_writes_the_report_and_summary(
    tmp_path: Path,
) -> None:
    repo, base, _ = scratch_repo(tmp_path)
    head = commit_change(repo, "scripts/calc.py", "def add(a, b):\n    return a + b + 0\n")
    commands: list[list[str]] = []

    def mutate(command: list[str]) -> int:
        commands.append(command)
        survivor = mr.Survivor("calc.x_add__mutmut_1", "scripts/calc.py", 2, "-a\n+b")
        modules = {"calc": mr.Module(3, 1, 0, 0, 0, 0, True, (survivor,))}
        # As mutation_run.py does, it makes the report's directory.
        target = Path(command[4])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(mr.dump_report(mr.Report("infrastructure", "a" * 40, None, modules)))
        return 0

    out = tmp_path / "out" / "pr-report.json"
    summary = tmp_path / "summary.md"
    env = {"GITHUB_REPOSITORY": "troupe-run/infrastructure", "GITHUB_STEP_SUMMARY": str(summary)}
    assert pr.main(["run", base, head, str(out), "--pr-head", HEAD], env, repo, mutate) == 0
    [command] = commands
    assert command[1:4] == [str(repo / "scripts" / "mutation_run.py"), "infrastructure", str(repo)]
    assert command[4] == str(out.with_suffix(".mutants.json"))
    assert command[5:] == ["--only", json.dumps({"scripts": ["calc.x_add__mutmut_*"]})]
    fields = json.loads(out.read_text(encoding="utf-8"))
    assert {k: fields[k] for k in ("repository", "nothing", "finished", "mutants", "caught")} == {
        "repository": "infrastructure",
        "nothing": False,
        "finished": True,
        "mutants": 4,
        "caught": 3,
    }
    assert [s["line"] for s in fields["survivors"]] == [2]
    assert fields["head"] == HEAD
    assert "Measured at `abc1234`" in summary.read_text(encoding="utf-8")
    assert set(fields["timings"]) == {"plan", "mutation", "total"}
    assert summary.read_text(encoding="utf-8") == pr.comment(
        pr.load_pr_report(out.read_text(encoding="utf-8"))
    )


def test_a_run_that_changed_no_target_mutates_nothing(tmp_path: Path) -> None:
    repo, base, _ = scratch_repo(tmp_path)
    head = commit_change(repo, "README.md", "y\n")
    called: list[list[str]] = []

    def mutate(command: list[str]) -> int:
        called.append(command)
        return 0

    out = tmp_path / "pr-report.json"
    env = {"GITHUB_REPOSITORY": "troupe-run/infrastructure"}
    assert pr.main(["run", base, head, str(out), "--pr-head", HEAD], env, repo, mutate) == 0
    fields = json.loads(out.read_text(encoding="utf-8"))
    assert (fields["nothing"], fields["mutants"], set(fields["timings"])) == (
        True,
        0,
        {"plan", "total"},
    )
    assert called == []


def test_a_failed_mutation_run_fails_the_report_naming_its_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, base, _ = scratch_repo(tmp_path)
    head = commit_change(repo, "scripts/calc.py", "def add(a, b):\n    return b + a\n")
    out = tmp_path / "pr-report.json"
    env = {"GITHUB_REPOSITORY": "troupe-run/infrastructure"}
    assert pr.main(["run", base, head, str(out), "--pr-head", HEAD], env, repo, lambda c: 3) == 2
    assert capsys.readouterr().err == "mutation_pr: mutation_run.py failed (exit 3)\n"
    assert not out.exists()


def test_an_unknown_base_fails_naming_the_range(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, _, head = scratch_repo(tmp_path)
    env = {"GITHUB_REPOSITORY": "troupe-run/infrastructure"}
    assert (
        pr.main(
            ["run", "f" * 40, head, str(tmp_path / "r.json"), "--pr-head", HEAD],
            env,
            repo,
            lambda c: 0,
        )
        == 2
    )
    assert f"mutation_pr: git diff {'f' * 40}...{head} failed" in capsys.readouterr().err


# The comment's text


def test_the_comment_in_full() -> None:
    fields = report_fields()
    assert (
        pr.comment(pr.load_pr_report(json.dumps(fields)))
        == "\n".join(
            [
                pr.MARKER,
                f"<!-- mutation-pr-head: {HEAD} -->",
                "### Mutation testing of this pull request's changes",
                "",
                "Measured at `abc1234`, the pull request's head this run mutated.",
                "",
                "6 mutants on changed code: 5 caught, **1 surviving on changed lines**.",
                "",
                "No test fails when these changed lines are changed:",
                "",
                "- `a.py:7` `m.x_f__mutmut_7`: `-a / +b`",
                "",
                "Add a test that fails for each, or exempt a line with the tool's own comment and "
                "a reason (`# pragma: no mutate`, "
                "`// Stryker disable next-line <mutator>: <reason>`).",
                "",
                "This is a report: it doesn't block the merge (lint-mutation design D9).",
                "",
                "Time: plan 0s, mutation 61s, total 62s",
            ]
        )
        + "\n"
    )


def test_a_comment_with_nothing_mutated_says_only_that() -> None:
    fields = pr.pr_report("infrastructure", [], None, {"total": 1.0}, head=HEAD)
    text = pr.comment(pr.load_pr_report(json.dumps(fields)))
    assert "No file this repository mutation tests changed, so nothing was mutated.\n" in text
    assert "No test fails" not in text
    assert "mutants on changed code" not in text


@pytest.mark.parametrize(
    ("count", "more"), [(30, None), (31, "- and 1 more, in the run's summary")]
)
def test_the_comment_lists_thirty_survivors_then_counts_the_rest(
    count: int, more: str | None
) -> None:
    survivors = [vars(survivor("a.py", n + 1)) for n in range(count)]
    text = pr.comment(pr.load_pr_report(json.dumps(report_fields(survivors=survivors))))
    assert text.count("`m.x_f__mutmut_") == 30
    assert (more in text) if more else ("more, in the run's summary" not in text)


def test_a_report_that_isnt_one_load_pr_report_read_is_refused() -> None:
    with pytest.raises(ms.SettingsError, match="isn't one load_pr_report read"):
        pr.comment({**report_fields(), "timings": []})
    with pytest.raises(ms.SettingsError, match="a survivor in the report isn't an object"):
        pr.comment({**report_fields(), "survivors": ["x"]})


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ([], "the pull request report isn't an object"),
        ({**report_fields(), "caught": 1.5}, "the pull request report's caught is 1.5"),
        ({**report_fields(), "survivors": {}}, "the pull request report's survivors isn't a list"),
        (
            {**report_fields(), "timings": {"plan": True}},
            "the pull request report's timings aren't seconds by step",
        ),
        (
            {**report_fields(), "finished": 1},
            "the pull request report's finished isn't true or false",
        ),
    ],
)
def test_a_malformed_report_is_refused_with_its_message(fields: object, message: str) -> None:
    with pytest.raises(ms.SettingsError) as raised:
        pr.load_pr_report(json.dumps(fields))
    assert str(raised.value).startswith(message)


# Globs and diffs at the edges


@pytest.mark.parametrize(
    ("path", "glob", "matches"),
    [
        ("src/a.ts", "src/?.ts", True),
        ("src/ab.ts", "src/?.ts", False),
        ("src/a/b.ts", "src/?/b.ts", True),
        ("src/x/y/z", "src/**", True),
        ("src/axts", "src/a.ts", False),  # a dot is a dot
        ("a/b", "a*b", False),  # * never crosses /
    ],
)
def test_glob_edges(path: str, glob: str, matches: bool) -> None:
    assert pr.glob_match(path, glob) is matches


def test_a_hunk_before_any_file_header_is_ignored_and_a_count_of_zero_adds_nothing() -> None:
    diff = "@@ -1 +1 @@\n+++ b/a.py\n@@ -3 +3,0 @@\n@@ -5 +5 @@\n"
    assert pr.changed_lines(diff) == {"a.py": {5}}


def test_a_changed_test_file_or_non_python_file_is_never_mutated() -> None:
    unit = ms.Unit("scripts", "scripts", "scripts/tests", "unit")
    repository = ms.Repository("infrastructure", "mutmut", units=(unit,))
    changed = {"scripts/tests/test_a.py": {1}, "scripts/a.txt": {1}, "scripts/b.py": {2}}
    targets = pr.plan(repository, changed, lambda path: "def f():\n    return 1\n")
    assert targets == [pr.Target("scripts", ("b.x_f__mutmut_*",), {"scripts/b.py": [2]})]


def test_a_timing_for_an_unknown_step_is_refused_so_no_key_reaches_the_comment() -> None:
    fields = report_fields(timings={"[x](https://example.invalid) @owner": 1.0})
    with pytest.raises(ms.SettingsError) as raised:
        pr.load_pr_report(json.dumps(fields))
    assert str(raised.value) == (
        "the pull request report's timings name '[x](https://example.invalid) @owner', "
        "not one of ['mutation', 'plan', 'total']"
    )


def test_a_unit_whose_changed_functions_have_no_mutants_leaves_the_others_report_standing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#496, through mutation_run.py itself with only mutmut faked: troupe-vcs-files' one change
    is a method returning None, which mutmut makes no mutant of; troupe's change is mutated."""
    from conftest import git

    import mutation_run as run

    repo = tmp_path / "repo"
    for package, text in [
        ("troupe", "def add(a, b):\n    return a + b\n"),
        ("troupe-vcs-files", "class Files:\n    def name(self):\n        return 'files'\n"),
    ]:
        module = repo / "packages" / package / "src" / package.replace("-", "_")
        module.mkdir(parents=True)
        (module / "core.py").write_text(text, encoding="utf-8")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "Test")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base", "--author=Test <test@example.invalid>")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    (repo / "packages/troupe/src/troupe/core.py").write_text(
        "def add(a, b):\n    return a + b + 1\n", encoding="utf-8"
    )
    head = commit_change(
        repo,
        "packages/troupe-vcs-files/src/troupe_vcs_files/core.py",
        "class Files:\n    def name(self):\n        return 'files'\n\n"
        "    def remote_url(self):\n        return None\n",
    )
    sep = "ǁ"
    asked: list[list[str]] = []

    def mutmut(
        command: list[str], cwd: Path, timeout: float, *, tail: list[str] | None = None
    ) -> int:
        asked.append(command[2:])
        meta = cwd / "mutants" / "src" / cwd.name.replace("-", "_") / "core.py.meta"
        meta.parent.mkdir(parents=True, exist_ok=True)
        if cwd.name == "troupe-vcs-files":
            # What mutmut 3.8.1 leaves: the other method's mutants, its stats, and exit 1.
            names = {f"troupe_vcs_files.core.x{sep}Files{sep}name__mutmut_1": None}
            meta.write_text(json.dumps({"exit_code_by_key": names}), encoding="utf-8")
            (cwd / "mutants" / "mutmut-stats.json").write_text("{}", encoding="utf-8")
            return 1
        codes = {"troupe.core.x_add__mutmut_1": 1, "troupe.core.x_add__mutmut_2": 1}
        meta.write_text(json.dumps({"exit_code_by_key": codes}), encoding="utf-8")
        return 0

    monkeypatch.setattr(run, "SETTINGS", SETTINGS_THREE)
    monkeypatch.setattr(run, "mutmut_bin", lambda: "mutmut")
    monkeypatch.setattr(run, "shown", lambda *_: {})
    out = tmp_path / "out" / "pr-report.json"
    env = {"GITHUB_REPOSITORY": "troupe-run/troupe"}
    code = pr.main(
        ["run", base, head, str(out), "--pr-head", HEAD],
        env,
        repo,
        lambda c: run.main(c[2:], mutmut),
    )
    assert code == 0
    assert asked == [
        ["troupe.core.x_add__mutmut_*"],
        [f"troupe_vcs_files.core.x{sep}Files{sep}remote_url__mutmut_*"],
    ]
    fields = json.loads(out.read_text(encoding="utf-8"))
    assert {k: fields[k] for k in ("nothing", "finished", "mutants", "caught")} == {
        "nothing": False,
        "finished": True,
        "mutants": 2,
        "caught": 2,
    }


# The head a report measured, and the notice once the pull request moves on (design D4, D5)


def report_comment(current: str | None = None) -> str:
    return pr.comment(pr.load_pr_report(json.dumps(report_fields())), current)


NOTICE = (
    "> **Not current.** This report measured `abc1234`, and the pull request's head is now "
    "`def5678`. Later pushes weren't mutated: to mutate the current head, add the `mutate` label."
)


def test_the_comment_names_the_head_it_measured_after_the_marker() -> None:
    lines = report_comment().splitlines()
    assert lines[:2] == [pr.MARKER, f"<!-- mutation-pr-head: {HEAD} -->"]
    assert "Measured at `abc1234`, the pull request's head this run mutated." in lines
    assert "Not current" not in report_comment()


def test_a_comment_for_the_current_head_has_no_notice() -> None:
    assert report_comment(HEAD) == report_comment()


def test_a_comment_written_after_a_push_says_it_isnt_current() -> None:
    text = report_comment(LATER)
    assert NOTICE in text
    lines = text.splitlines()
    # Right under the heading, before what the report says.
    heading = lines.index("### Mutation testing of this pull request's changes")
    assert lines[heading + 1] == pr.STALE_BEGIN
    assert lines.index(NOTICE) < lines.index(
        "Measured at `abc1234`, the pull request's head this run mutated."
    )


def test_marking_a_comment_after_a_push_adds_the_notice_once() -> None:
    marked = pr.mark(report_comment(), LATER)
    assert marked == report_comment(LATER)
    assert pr.mark(marked, LATER) == marked
    assert marked.count(pr.STALE_BEGIN) == 1


def test_marking_after_another_push_names_the_new_head_in_the_one_notice() -> None:
    newer = "fedcba9" + "0" * 33
    marked = pr.mark(pr.mark(report_comment(), LATER), newer)
    assert marked.count(pr.STALE_BEGIN) == 1
    assert "the pull request's head is now `fedcba9`" in marked
    assert "`def5678`" not in marked


def test_a_head_back_at_the_measured_one_loses_the_notice() -> None:
    assert pr.mark(report_comment(LATER), HEAD) == report_comment()


def test_a_comment_edited_on_github_with_crlf_is_still_marked() -> None:
    body = report_comment().replace("\n", "\r\n")
    assert pr.mark(body, LATER) == report_comment(LATER)


@pytest.mark.parametrize("ending", ["", "\n\n"])
def test_a_body_given_back_without_its_last_newline_or_with_more_marks_the_same(
    ending: str,
) -> None:
    body = report_comment().rstrip("\n") + ending
    assert pr.mark(body, LATER) == report_comment(LATER)
    assert pr.mark(body, HEAD) == report_comment()


def test_a_comment_from_before_reports_named_their_head_says_it_cant_tell() -> None:
    old = "\n".join(
        [pr.MARKER, "### Mutation testing of this pull request's changes", "", "Time: total 1s", ""]
    )
    marked = pr.mark(old, LATER)
    assert (
        "> **Not current.** This report doesn't name the head it measured, and pushes since it was "
        "written weren't mutated (the pull request's head is now `def5678`). To mutate the current "
        "head, add the `mutate` label."
    ) in marked
    assert pr.mark(marked, LATER) == marked


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("hello\n", "isn't the mutation report's comment: its first line isn't the marker"),
        (
            f"{pr.MARKER}\n<!-- mutation-pr-head: abc -->\n### x\n",
            "the comment's head line '<!-- mutation-pr-head: abc -->' doesn't name a full "
            "commit hash",
        ),
        (f"{pr.MARKER}\nno heading\n", "the comment has no '### ' heading to put the notice under"),
    ],
)
def test_a_comment_that_cant_be_marked_is_refused_naming_why(body: str, message: str) -> None:
    with pytest.raises(ms.SettingsError, match=message):
        pr.mark(body, LATER)


@pytest.mark.parametrize("bad", ["abc1234", "A" * 40, "g" * 40, "", "a" * 41])
def test_a_head_that_isnt_a_full_commit_hash_is_refused_naming_it(bad: str) -> None:
    with pytest.raises(ms.SettingsError, match=f"{bad!r} isn't a full commit hash"):
        pr.commit_hash(bad, "--current")


def test_the_mark_command_prints_the_marked_body(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = tmp_path / "body.md"
    body.write_text(report_comment(), encoding="utf-8")
    assert pr.main(["mark", str(body), "--current", LATER]) == 0
    assert capsys.readouterr().out == report_comment(LATER)


def test_the_comment_command_applies_the_current_head(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report_fields()), encoding="utf-8")
    assert pr.main(["comment", str(path), "--current", LATER]) == 0
    assert capsys.readouterr().out == report_comment(LATER)


@pytest.mark.parametrize(
    "argv",
    [
        ["mark", "BODY", "--current", "abc"],
        ["comment", "REPORT", "--current", "abc"],
        ["run", "a", "b", "OUT", "--pr-head", "abc"],
    ],
)
def test_a_malformed_head_argument_fails_naming_it(
    argv: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "BODY").write_text(report_comment(), encoding="utf-8")
    (tmp_path / "REPORT").write_text(json.dumps(report_fields()), encoding="utf-8")
    argv = [str(tmp_path / a) if a in {"BODY", "REPORT", "OUT"} else a for a in argv]
    assert pr.main(argv, {"GITHUB_REPOSITORY": "troupe-run/infrastructure"}) == 2
    assert "'abc' isn't a full commit hash" in capsys.readouterr().err


def test_a_run_without_the_head_it_measures_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as raised:
        pr.main(["run", "a", "b", str(tmp_path / "r.json")])
    assert raised.value.code == 2
