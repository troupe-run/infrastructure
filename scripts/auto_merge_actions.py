"""The Dependabot path's GitHub Actions updates (spec: auto-merge-dependabot, the Actions
requirements; merge-app-reruns-and-actions design D3-D5; #588): the reader of an Actions file's
`uses:` pins, the versions they move between, and the check that each new SHA pin is the commit its
tag names. auto_merge_dependabot.py calls it from the update and diff conditions; auto_merge.py
keeps its reading on the pull request, so `protected` exempts only a file it proved (design D6).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from auto_merge_dependabot import UnreadableError, Update, update_kind
from auto_merge_github import GitHub, NotFoundError, _dict, _text

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest

_USES = re.compile(
    r"(?P<lead>\s*(?:-\s+)?uses:\s*)(?P<action>[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+)"
    r"@(?P<ref>[^\s#]+)(?:\s+#\s*(?P<comment>\S+))?\s*"
)
"""One `uses:` line of a workflow step, as Dependabot writes it: an action, a reference, and for a
SHA pin a comment holding only its version's tag."""
_SHA = re.compile(r"[0-9a-f]{40}\Z")
_TAG = re.compile(r"v?(?P<version>\d+(?:\.\d+)*)\Z")


@dataclass(frozen=True)
class Pin:
    """One `uses:` reference to an action."""

    action: str
    """As written: `owner/repo`, or `owner/repo/path` for an action in a subdirectory."""
    ref: str
    tag: str
    """The tag its version is read from: the reference itself, or the comment beside a SHA."""
    version: str

    @property
    def repository(self) -> str:
        """The action's repository, the name Dependabot's metadata gives it."""
        return "/".join(self.action.split("/")[:2])

    @property
    def sha(self) -> str | None:
        return self.ref if _SHA.match(self.ref) else None


@dataclass(frozen=True)
class Move:
    """One `uses:` line whose pin changes."""

    path: str
    line: int
    old: Pin
    new: Pin


def _pin(match: re.Match[str], line: int) -> Pin:
    action, ref, comment = match.group("action"), match.group("ref"), match.group("comment")
    tag = comment if _SHA.match(ref) else ref
    if _SHA.match(ref) and comment is None:
        raise UnreadableError(f"line {line}: {action}@{ref[:7]} has no version comment")
    if not _SHA.match(ref) and comment is not None:
        raise UnreadableError(f"line {line}: {action}@{ref} has a comment, but isn't a SHA pin")
    version = _TAG.match(tag or "")
    if version is None:
        raise UnreadableError(f"line {line}: {action}@{ref} has no version that can be read")
    return Pin(action, ref, str(tag), version.group("version"))


def _ending(line: str) -> str:
    return line[len(line.rstrip("\r\n")) :]


def pin_moves(path: str, before: bytes, after: bytes, named: Iterable[str]) -> list[Move]:
    """Raise UnreadableError unless the file's only change is `uses:` pins of the actions named,
    line for line (design D3); return those changes."""
    names = set(named)
    try:
        old_lines = before.decode().splitlines(keepends=True)
        new_lines = after.decode().splitlines(keepends=True)
    except UnicodeDecodeError as error:
        raise UnreadableError(f"it isn't UTF-8 text: {error}") from error
    if len(old_lines) != len(new_lines):
        raise UnreadableError(f"lines were added or removed ({len(old_lines)} to {len(new_lines)})")
    moves = []
    for number, (old, new) in enumerate(zip(old_lines, new_lines, strict=True), start=1):
        if old == new:
            continue
        was = _USES.fullmatch(old.rstrip("\r\n"))
        now = _USES.fullmatch(new.rstrip("\r\n"))
        if was is None or now is None or was.group("lead") != now.group("lead"):
            raise UnreadableError(f"line {number} changes more than a `uses:` pin")
        if _ending(old) != _ending(new):
            raise UnreadableError(f"line {number} changes its line ending")
        if was.group("action") != now.group("action"):
            raise UnreadableError(
                f"line {number} changes the action, {was.group('action')} to {now.group('action')}"
            )
        move = Move(path, number, _pin(was, number), _pin(now, number))
        if move.new.repository not in names:
            raise UnreadableError(
                f"line {number} pins {move.new.repository}, which Dependabot doesn't name"
            )
        moves.append(move)
    return moves


@dataclass(frozen=True)
class Reading:
    """Every changed Actions file of a pull request: the pins that move, the files proved to
    change only pins, and why each other one is more."""

    moves: tuple[Move, ...] = ()
    proven: frozenset[str] = frozenset()
    problems: dict[str, str] = field(default_factory=dict)


def read(pr: PullRequest) -> Reading:
    moves: list[Move] = []
    proven: set[str] = set()
    problems: dict[str, str] = {}
    for file in pr.files:
        path = _text(file.get("filename"), "filename")
        if not pr.rules.dependabot.is_actions(path):
            continue
        if file.get("status") != "modified":
            problems[path] = f"it's {file.get('status')}, not modified"
            continue
        try:
            before, after = pr.show(pr.base, path), pr.show(pr.head, path)
            if before is None or after is None:
                raise UnreadableError("it isn't there at both the merge base and the head")
            moves.extend(pin_moves(path, before, after, (u.name for u in pr.updates)))
        except UnreadableError as error:
            problems[path] = str(error)
        else:
            proven.add(path)
    return Reading(tuple(moves), frozenset(proven), problems)


def tag_commit(gh: GitHub, repository: str, tag: str) -> str:
    """The commit ``tag`` names in ``repository``, through one annotated tag at most (design D5)."""
    try:
        ref = _dict(gh.get(f"repos/{repository}/git/ref/tags/{tag}"), f"{repository}'s tag {tag}")
    except NotFoundError:
        raise UnreadableError(f"{repository} has no tag {tag}") from None
    target = _dict(ref.get("object"), f"{repository}'s tag {tag}")
    if target.get("type") == "tag":
        sha = _text(target.get("sha"), f"{repository}'s tag {tag}")
        annotated = _dict(gh.get(f"repos/{repository}/git/tags/{sha}"), f"tag object {sha[:7]}")
        target = _dict(annotated.get("object"), f"tag object {sha[:7]}")
    if target.get("type") != "commit":
        raise UnreadableError(f"{repository}'s tag {tag} doesn't name a commit")
    return _text(target.get("sha"), f"{repository}'s tag {tag}")


def judge(
    pr: PullRequest, named: Update, moves: Sequence[Move], allowed: Sequence[str]
) -> tuple[str, str | None]:
    """What one named action's update was seen as, and why it doesn't qualify, or None (design D4,
    D5). Raises UnreadableError."""
    pairs = sorted({(m.old.version, m.new.version) for m in moves})
    moved = ", ".join(f"{old} to {new}" for old, new in pairs)
    if len(pairs) > 1:
        return f"{named.name} {moved}", f"{named.name}'s pins move differently: {moved}"
    old, new = pairs[0]
    kind = update_kind(old, new)
    seen = f"{named.name} {old} to {new} ({kind}, {len(moves)} pin(s))"
    if new != named.version:
        return seen, f"{named.name}: the pins say {new}, Dependabot says {named.version}"
    if named.kind is not None and kind != named.kind:
        return seen, f"{named.name} {old} to {new} is {kind}, Dependabot says {named.kind}"
    if kind not in allowed:
        return seen, f"{named.name} {old} to {new} is a {kind} update"
    for repository, tag, sha in sorted({(m.new.repository, m.new.tag, m.new.sha) for m in moves}):
        if sha is None:
            continue
        commit = tag_commit(pr.gh, repository, tag)
        if commit != sha:
            return seen, (
                f"{repository}@{sha[:7]} is pinned as {tag}, but {tag} names {commit[:7]}"
            )
    return seen, None
