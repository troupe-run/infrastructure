"""A comment-only Python change runs the scopes a repository declares for it, not the full check
(#593; cheap-rules-and-comment-scope design D2-D4)."""

import io
from collections.abc import Callable

import pytest
from conftest import Repo, git

import guard

CORE = b'"""Core."""\n\n\ndef add(a: int, b: int) -> int:\n    # Sum them.\n    return a + b\n'


def edited(old: bytes, new: bytes) -> bytes:
    assert old in CORE
    return CORE.replace(old, new)


# What counts as comment-only (design D2)


@pytest.mark.parametrize(
    "after",
    [
        edited(b"# Sum them.", b"# Add them up."),
        edited(b"    return", b"    # Plain addition.\n    return"),
        edited(b"\n\n\ndef", b"\n# A section.\n\n\ndef"),
        edited(b"    return a + b\n", b"    return a + b  # no overflow in Python\n"),
        edited(b"    # Sum them.\n", b""),
    ],
    ids=["changed", "added line", "added between blank lines", "trailing", "removed"],
)
def test_a_change_to_plain_comments_is_comment_only(after: bytes) -> None:
    assert guard.comment_only(CORE, after)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (CORE, edited(b'"""Core."""', b'"""The core."""')),
        (CORE, edited(b"return a + b", b"return a + b  # type: ignore[operator]")),
        (CORE, edited(b"return a + b", b"return a + b  # noqa: E501")),
        (CORE, edited(b"return a + b", b"return a + b  # NOQA")),
        (CORE, edited(b"return a + b", b"return a + b  # pragma: no cover")),
        (CORE, b"# mypy: disallow-any-expr\n" + CORE),
        (CORE, edited(b"def add", b"# fmt: off\ndef add")),
        (CORE, edited(b"return a + b", b"return a + b  # pyright: ignore")),
        (CORE, b"# -*- coding: latin-1 -*-\n" + CORE),
        (CORE, b"# -*- coding: utf-8 -*-\n" + CORE),
        (CORE, b"#!/usr/bin/env python3\n" + CORE),
        (b"#!/usr/bin/env python3\n" + CORE, b"#!/usr/bin/python3\n" + CORE),
        (CORE, edited(b"return a + b", b"return a - b  # Subtract.")),
        (CORE, edited(b"    return a + b", b"        return a + b")),
        (None, CORE),
        (CORE, None),
        (CORE, CORE),
        (b"x = (\n# a\n", b"x = (\n# b\n"),
        (b'x = """open\n# a\n', b'x = """open\n# b\n'),
        (CORE, b"def f():\n  x = 1\n y = 2\n"),
        (b"\xff\xfe# a\n", b"\xff\xfe# b\n"),
    ],
    ids=[
        "docstring",
        "type ignore",
        "noqa",
        "noqa upper case",
        "pragma",
        "mypy",
        "fmt",
        "pyright",
        "encoding line",
        "encoding line, the default",
        "shebang added",
        "shebang changed",
        "code beside a comment",
        "indentation",
        "new file",
        "deleted file",
        "unchanged",
        "unclosed bracket both sides",
        "unterminated string both sides",
        "bad dedent",
        "undecodable both sides",
    ],
)
def test_anything_else_is_not_comment_only(before: bytes | None, after: bytes | None) -> None:
    assert not guard.comment_only(before, after)


# The declaration's [comments] table (design D3)

GATES = """\
version = 1

[skip]
paths = ["tools/**"]

[scopes.gates]
paths = []

[scopes.docs]
paths = ["docs/**"]
"""
OPTED_IN = GATES + '\n[comments]\nscopes = ["gates"]\n'


def test_a_declaration_without_comments_reads_none() -> None:
    assert guard.check_paths(GATES).comments == ()


def test_a_comments_table_names_its_scopes() -> None:
    assert guard.check_paths(OPTED_IN).comments == ("gates",)


NOT_A_TABLE = GATES.replace("version = 1\n", 'version = 1\ncomments = ["gates"]\n')


@pytest.mark.parametrize(
    ("text", "words"),
    [
        (GATES + '[comments]\nscopes = ["gates"]\nfiles = []\n', "unknown key `files`"),
        (GATES + "[comments]\n", "comments.scopes is missing"),
        (GATES + "[comments]\nscopes = []\n", "not a non-empty list"),
        (GATES + '[comments]\nscopes = "gates"\n', "not a non-empty list"),
        (GATES + "[comments]\nscopes = [1]\n", "not a non-empty list"),
        (GATES + '[comments]\nscopes = ["lint"]\n', "`lint`, which no `[scopes.lint]` table"),
        (NOT_A_TABLE, "comments is not a table"),
    ],
    ids=["unknown key", "missing", "empty", "a string", "not strings", "undeclared", "not a table"],
)
def test_a_malformed_comments_table_is_refused_naming_the_problem(text: str, words: str) -> None:
    with pytest.raises(guard.CheckPathsError) as error:
        guard.check_paths(text)
    assert words in error.value.problem
    assert "[comments]" in error.value.fix


# Deciding the scope (design D4)


class Judge:
    """A comment-only test that answers from a set, and records what it was asked."""

    def __init__(self, *comment_only: str) -> None:
        self.comment_only = set(comment_only)
        self.asked: list[str] = []

    def __call__(self, path: str) -> bool:
        self.asked.append(path)
        return path in self.comment_only


def test_a_comment_only_file_no_group_names_runs_the_comment_scopes() -> None:
    scope = guard.check_scope(["src/core.py"], guard.check_paths(OPTED_IN), Judge("src/core.py"))
    assert scope == guard.Scope(
        full=False, names=("gates",), matched=("src/core.py (comments only)",)
    )


def test_a_comment_only_file_beside_a_docs_path_runs_both_sorted() -> None:
    judge = Judge("src/core.py")
    scope = guard.check_scope(["src/core.py", "docs/a.md"], guard.check_paths(OPTED_IN), judge)
    assert scope.args == ("--scope", "docs", "--scope", "gates")
    assert judge.asked == ["src/core.py"]


def test_a_skipped_comment_only_file_stays_skipped_and_isnt_tokenized() -> None:
    judge = Judge("tools/run.py")
    scope = guard.check_scope(["tools/run.py"], guard.check_paths(OPTED_IN), judge)
    assert not scope.full
    assert scope.names == ()
    assert judge.asked == []


def test_a_file_that_isnt_comment_only_runs_the_full_check() -> None:
    assert guard.check_scope(["src/core.py"], guard.check_paths(OPTED_IN), Judge()).full


def test_without_a_comments_table_or_a_test_the_full_check_runs_untokenized() -> None:
    judge = Judge("src/core.py")
    assert guard.check_scope(["src/core.py"], guard.check_paths(GATES), judge).full
    assert guard.check_scope(["src/core.py"], guard.check_paths(OPTED_IN)).full
    assert judge.asked == []


def test_a_file_that_isnt_python_is_never_asked_about() -> None:
    judge = Judge("src/core.toml")
    assert guard.check_scope(["src/core.toml"], guard.check_paths(OPTED_IN), judge).full
    assert judge.asked == []


# End to end: the commit hook (design D4)


def opted_in_repo(make_repo: Callable[[], Repo]) -> Repo:
    """Hooks on, the opted-in declaration, a committed `src/core.py`, and a change branch whose
    HEAD a check passed."""
    repo = make_repo()
    repo.write(guard.CHECK_PATHS, OPTED_IN)
    (repo.path / "src").mkdir()
    (repo.path / "src/core.py").write_bytes(CORE)
    repo.hooks_on()
    repo.change("add-thing")
    repo.switch("add-thing")
    result = repo.commit("docs(openspec): propose add-thing")
    assert result.returncode == 0, result.stderr
    return repo


FULL = "guard: running scripts/check.py, the same check CI runs"


def test_a_comment_only_commit_runs_the_comment_scopes(make_repo: Callable[[], Repo]) -> None:
    repo = opted_in_repo(make_repo)
    (repo.path / "src/core.py").write_bytes(edited(b"# Sum them.", b"# Add them up."))
    result = repo.commit("docs(core): say what add does")
    assert result.returncode == 0, result.stderr
    assert "only src/core.py (comments only) is staged; running scripts/check.py --scope gates" in (
        result.stderr
    )
    assert FULL not in result.stderr


@pytest.mark.parametrize(
    "change",
    [
        lambda path: path.write_bytes(edited(b'"""Core."""', b'"""The core."""')),
        lambda path: path.write_bytes(edited(b"return a + b", b"return a + b  # type: ignore")),
        lambda path: path.with_name("new.py").write_bytes(b"# A new module.\n"),
        lambda path: path.write_bytes(b"x = (\n# Sum them.\n"),
    ],
    ids=["docstring", "type ignore", "new file", "untokenizable"],
)
def test_anything_else_commits_with_the_full_check(
    make_repo: Callable[[], Repo], change: Callable[[object], object]
) -> None:
    repo = opted_in_repo(make_repo)
    change(repo.path / "src/core.py")
    result = repo.commit("fix(core): change it")
    assert result.returncode == 0, result.stderr
    assert FULL in result.stderr


# CI: check-scope --base (design D4)


def ci_repo(make_repo: Callable[[], Repo]) -> Repo:
    """main with the declaration and `src/core.py`; a branch changing only its comments."""
    repo = make_repo()
    repo.write(guard.CHECK_PATHS, OPTED_IN)
    (repo.path / "src").mkdir()
    (repo.path / "src/core.py").write_bytes(CORE)
    git(repo.path, "add", "-A")
    git(repo.path, "commit", "-q", "-m", "chore: add core")
    git(repo.path, "switch", "-q", "-c", "comments")
    (repo.path / "src/core.py").write_bytes(edited(b"# Sum them.", b"# Add them up."))
    git(repo.path, "commit", "-q", "-am", "docs(core): say what add does")
    return repo


@pytest.mark.parametrize(
    ("base", "answer"),
    [("main", "scope=gates"), (None, "scope=full"), ("no-such-ref", "scope=full")],
    ids=["with a base", "without one", "an unreadable base"],
)
def test_check_scope_judges_comment_only_files_only_against_a_base(
    make_repo: Callable[[], Repo], base: str | None, answer: str
) -> None:
    repo = ci_repo(make_repo)
    out = io.StringIO()
    assert guard.run_check_scope(repo.path, ["src/core.py"], out, base=base) == 0
    assert out.getvalue().splitlines()[0] == answer
