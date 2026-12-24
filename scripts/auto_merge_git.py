"""Auto-merge's git data (specs: auto-merge, auto-merge-dependabot; auto-merge design D2,
dependabot-auto-merge design D6): one blobless bare clone per repository, the complexity measured on
copies of a change's files, and files read at two revisions. Nothing of a pull request's is run.
Split from auto_merge.py to keep each file one review's read.
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from auto_merge_github import AutoMergeError
from quality_gates import LANGUAGES, Function, GateError, excluded, lizard_functions

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest, Rules

OWNER = "troupe-run"
"""The organisation whose repositories auto-merge judges; auto_merge.py reads it from here."""


def _git(where: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(where), *args], capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise AutoMergeError(f"git {' '.join(args[:2])} failed: {done.stderr.strip()[-300:]}")
    return done.stdout


def changed_paths(clone: Path, base: str, head: str) -> list[str]:
    """Each file there at ``head`` that changed since ``base``, read NUL-separated, so a name git
    would quote (non-ASCII, a quote, a backslash) comes through as it is (#359's review)."""
    names = _git(
        clone, "diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", base, head, "--"
    )
    return [name for name in names.split("\0") if name]


def _copies(clone: Path, revision: str, paths: Iterable[str], into: Path) -> list[str]:
    present = []
    for path in paths:
        shown = subprocess.run(
            ["git", "-C", str(clone), "show", f"{revision}:{path}"],
            capture_output=True,
            check=False,
        )
        if shown.returncode != 0:
            continue  # not there at this revision
        target = into / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(shown.stdout)
        present.append(path)
    return present


def _by_name(functions: Iterable[Function]) -> dict[tuple[str, str], int]:
    """Each function's complexity, keyed by its file and name, not its signature: a function whose
    parameters change is edited, not new. Two of one name in a file count as their highest."""
    found: dict[tuple[str, str], int] = {}
    for function in functions:
        key = (function.path, function.name)
        found[key] = max(found.get(key, 0), function.complexity)
    return found


def complexity(clone: Path, base: str, head: str, rules: Rules, lizard: str) -> tuple[int, int]:
    """Over the functions that are new, or whose cyclomatic complexity rose (owner, 2026-11-19: the
    calibration's measure), the highest complexity and the sum of the rises, a new function
    counting whole. Measured with lizard on copies of the changed files at the base and the head;
    functions are matched by file and name. A refactor that lowers complexity, or an edit that adds
    no branching, counts for nothing."""
    extensions = tuple(ext for language in rules.languages for ext in LANGUAGES[language])
    changes = [
        path
        for path in changed_paths(clone, base, head)
        if path.endswith(extensions) and not excluded(path, rules.complexity_exclude)
    ]
    if not changes:
        return 0, 0
    with tempfile.TemporaryDirectory() as scratch:
        before_dir, after_dir = Path(scratch, "base"), Path(scratch, "head")
        try:
            before = _by_name(
                lizard_functions(lizard, before_dir, _copies(clone, base, changes, before_dir))
            )
            after = _by_name(
                lizard_functions(lizard, after_dir, _copies(clone, head, changes, after_dir))
            )
        except GateError as error:
            raise AutoMergeError(str(error)) from error
    rose = [
        (value, before.get(key, 0)) for key, value in after.items() if value > before.get(key, 0)
    ]
    highest = max((value for value, _ in rose), default=0)
    return highest, sum(value - old for value, old in rose)


class Clones:
    """One blobless bare clone per repository, fetched per pull request (design D2). It's also the
    pull request's git data (dependabot-auto-merge design D6)."""

    def __init__(self, root: Path, lizard: str) -> None:
        self.root = root
        self.lizard = lizard
        self.fetched: set[tuple[str, int]] = set()
        self.listed: dict[tuple[str, str, str], list[str]] = {}

    def clone(self, repository: str) -> Path:
        where = self.root / f"{repository}.git"
        if not where.exists():
            done = subprocess.run(
                ["git", "clone", "-q", "--bare", "--filter=blob:none", "--no-tags",
                 f"https://github.com/{OWNER}/{repository}.git", str(where)],
                capture_output=True, text=True, check=False,
            )  # fmt: skip
            if done.returncode != 0:
                raise AutoMergeError(f"couldn't clone {repository}: {done.stderr.strip()[-300:]}")
        return where

    def fetch(self, repository: str, number: int) -> Path:
        where = self.clone(repository)
        if (repository, number) not in self.fetched:
            pull = f"+refs/pull/{number}/head:refs/pr/{number}"
            _git(
                where,
                "fetch",
                "-q",
                "--no-tags",
                "origin",
                pull,
                "+refs/heads/main:refs/heads/main",
            )
            self.fetched.add((repository, number))
        return where

    def merge_base(self, repository: str, number: int, head: str) -> str:
        return _git(self.fetch(repository, number), "merge-base", "main", head).strip()

    def show(self, repository: str, revision: str, path: str) -> bytes | None:
        """The file at ``revision``, or None when it isn't there. A revision fetch() hasn't
        fetched is an error, not "no file"."""
        where = self.clone(repository)
        _git(where, "cat-file", "-e", f"{revision}^{{commit}}")
        shown = subprocess.run(
            ["git", "-C", str(where), "show", f"{revision}:{path}"],
            capture_output=True,
            check=False,
        )
        if shown.returncode != 0:
            listed = _git(where, "ls-tree", "--name-only", revision, "--", path)
            if listed.strip():
                raise AutoMergeError(f"git show {revision[:7]}:{path} failed")
            return None
        return shown.stdout

    def measure(self, pr: PullRequest) -> tuple[int, int]:
        where = self.fetch(pr.repository, pr.number)
        base = self.merge_base(pr.repository, pr.number, pr.head)
        return complexity(where, base, pr.head, pr.rules, self.lizard)

    def names(self, repository: str, revision: str, folder: str) -> list[str]:
        """The names of the files directly in ``folder`` (``""``: the root) at ``revision``, read
        from its tree, so no blob is fetched (limits-exclude-by-kind D3). A folder that isn't
        there has none; a revision fetch() hasn't fetched is an error. Each folder is listed once
        per revision, however many lock files it holds."""
        key = (repository, revision, folder)
        if key in self.listed:
            return list(self.listed[key])
        where = self.clone(repository)
        _git(where, "cat-file", "-e", f"{revision}^{{commit}}")
        listing = _git(where, "ls-tree", "-z", revision, "--", *([f"{folder}/"] if folder else []))
        names = []
        for entry in listing.split("\0"):
            info, _, path = entry.partition("\t")
            if info.split(" ")[1:2] == ["blob"]:
                names.append(path.rsplit("/", 1)[-1])
        self.listed[key] = names
        return list(names)
