"""The safe-PR rule's Dependabot path (spec: auto-merge-dependabot, "A Dependabot pull request is
judged on the Dependabot path"; dependabot-auto-merge design D2-D5, D8): its settings, the readers
of Dependabot's metadata, versions, lockfiles and manifests, and its conditions' logic, which
auto_merge.py names and records. Split from auto_merge.py to keep each file one review's read.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import auto_merge_runs
from auto_merge_github import _dict, _text, get_all
from quality_gates import excluded

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest

Result = tuple[bool, str]
"""A condition's result as auto_merge.Check takes it after its name: whether it holds, and what it
saw."""

DEPENDABOT_ID = 49699333
"""Dependabot's GitHub account (`dependabot[bot]`): GitHub's, not a policy, so not in the config."""
WEB_FLOW_ID = 19864447
"""`web-flow`, the committer GitHub gives the commits it makes and signs, Dependabot's included."""
UPDATE_TYPES = ("major", "minor", "patch")


class UnreadableError(Exception):
    """Something the Dependabot path reads isn't in the shape it expects, so it can't qualify."""


# --- Settings (design D8) -------------------------------------------------------------------------


@dataclass(frozen=True)
class DependabotRules:
    """`[dependabot]` in auto-merge.toml: one table for every governed repository."""

    updates: tuple[str, ...]
    manifests: tuple[str, ...]
    lockfiles: tuple[str, ...]
    pushers: tuple[str, ...]
    actions: tuple[str, ...] = ()
    """The workflow files whose `uses:` pins an Actions update may change
    (merge-app-reruns-and-actions design D2)."""

    def is_actions(self, path: str) -> bool:
        return excluded(path, self.actions)

    def is_manifest(self, path: str) -> bool:
        return excluded(path, self.manifests)

    def is_lockfile(self, path: str) -> bool:
        return excluded(path, self.lockfiles)


# --- Dependabot's metadata (design D4) ------------------------------------------------------------


@dataclass(frozen=True)
class Update:
    """One dependency a Dependabot commit says it updates."""

    name: str
    version: str
    kind: str | None
    """Dependabot's own `update-type`, as `major`, `minor` or `patch`, or None when it gives none,
    as for requirement ranges and indirect dependencies (dependabot-update-type design D1)."""


_FIELD = re.compile(r"(?P<key>[a-z-]+):\s*(?P<value>.*?)\s*\Z")
_UPDATE_TYPE = re.compile(r"version-update:semver-(?P<kind>major|minor|patch)\Z")


def _value(text: str) -> str:
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def _update(fields: Mapping[str, str]) -> Update:
    missing = [k for k in ("dependency-name", "dependency-version") if not fields.get(k)]
    if missing:
        raise UnreadableError(f"an updated dependency has no {missing[0]}")
    if "update-type" not in fields:
        return Update(fields["dependency-name"], fields["dependency-version"], None)
    kind = _UPDATE_TYPE.match(fields["update-type"])
    if kind is None:
        raise UnreadableError(f"update-type {fields['update-type']!r} isn't a semver update type")
    return Update(fields["dependency-name"], fields["dependency-version"], kind.group("kind"))


def updates_in(message: str) -> list[Update]:
    """The `updated-dependencies` block of one Dependabot commit message, read strictly: a list of
    `- dependency-name:` items with indented `key: value` lines, ending at `...`."""
    lines = message.splitlines()
    try:
        start = lines.index("updated-dependencies:")
    except ValueError:
        raise UnreadableError("the commit has no updated-dependencies block") from None
    found: list[Update] = []
    fields: dict[str, str] | None = None
    for line in lines[start + 1 :]:
        if line == "...":
            break
        if line.startswith("- "):
            if fields is not None:
                found.append(_update(fields))
            fields, line = {}, line[2:]
        elif not line.startswith("  ") or fields is None:
            raise UnreadableError(
                f"the updated-dependencies block has a line it can't read: {line!r}"
            )
        match = _FIELD.match(line.strip())
        if match is None:
            raise UnreadableError(
                f"the updated-dependencies block has a line it can't read: {line!r}"
            )
        fields[match.group("key")] = _value(match.group("value"))
    else:
        raise UnreadableError("the updated-dependencies block doesn't end with `...`")
    if fields is None:
        raise UnreadableError("the updated-dependencies block names no dependency")
    found.append(_update(fields))
    return found


def updates_of(messages: Iterable[str]) -> list[Update]:
    """Every commit's updates, each dependency once; two commits disagreeing about one is
    unreadable."""
    seen: dict[str, Update] = {}
    for message in messages:
        for update in updates_in(message):
            if seen.get(update.name, update) != update:
                raise UnreadableError(f"the commits disagree about {update.name}")
            seen[update.name] = update
    if not seen:
        raise UnreadableError("no commit names an updated dependency")
    return list(seen.values())


# --- Versions (design D4) -------------------------------------------------------------------------

_VERSION = re.compile(r"\d+(?:\.\d+)*\Z")


def update_kind(old: str, new: str) -> str:
    """`major`, `minor` or `patch`, from the first of the versions' leading numbers that differs. A
    0.y.z version is read the same way, so a y change is minor (owner, 2026-12-01)."""
    for version in (old, new):
        if not _VERSION.match(version):
            raise UnreadableError(
                f"version {version!r} can't be compared (only numbers and dots can)"
            )
    before = [int(part) for part in old.split(".")]
    after = [int(part) for part in new.split(".")]
    width = max(len(before), len(after))
    before += [0] * (width - len(before))
    after += [0] * (width - len(after))
    if after <= before:
        raise UnreadableError(f"{old} to {new} isn't an upgrade")
    index = next(i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b)
    return UPDATE_TYPES[min(index, 2)]


_BOUND = re.compile(r"(?P<operator><=|>=|==|!=|~=|<|>|\^|~|=)?(?P<version>.+)")


def _bounds(spec: str) -> dict[str, str]:
    """A version specifier's bounds by operator (none is ""), as Dependabot writes a range."""
    found: dict[str, str] = {}
    if "||" in spec:
        raise UnreadableError(f"{spec!r} is a choice of ranges, which can't be counted")
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        match = _BOUND.fullmatch(part)
        if match is None:
            raise UnreadableError(f"{part!r} in {spec!r} isn't an operator and a version")
        operator = match.group("operator") or ""
        if operator in found:
            raise UnreadableError(f"{spec!r} has two {operator or 'bare'} bounds")
        found[operator] = match.group("version")
    return found


def specifier_kind(old: str, new: str) -> str | None:
    """The kind of a move from one specifier to another: the bounds paired by operator, as
    Dependabot reorders them, each that changes counted by update_kind, the largest winning. None
    when no bound changes (dependabot-update-type design D2; range_kind in dependabot_issues.py)."""
    before, after = _bounds(old), _bounds(new)
    if before.keys() != after.keys():
        raise UnreadableError(f"{old!r} and {new!r} don't have the same operators")
    kinds = [update_kind(before[o], after[o]) for o in before if before[o] != after[o]]
    return min(kinds, key=UPDATE_TYPES.index) if kinds else None


def normalise(name: str) -> str:
    """A Python distribution name as PEP 503 compares it."""
    return re.sub(r"[-_.]+", "-", name).lower()


def lockfile_version(path: str, text: bytes | None, name: str) -> str | None:
    """The version a lockfile pins ``name`` to, or None when it doesn't list it (or isn't there)."""
    if text is None:
        return None
    base = PurePosixPath(path).name
    try:
        if base == "uv.lock":
            packages = tomllib.loads(text.decode()).get("package", [])
            if not isinstance(packages, list):
                raise UnreadableError(f"{path} has no package list")
            versions = [
                p.get("version")
                for p in packages
                if isinstance(p, dict) and normalise(str(p.get("name", ""))) == normalise(name)
            ]
            if len(versions) > 1:
                raise UnreadableError(f"{path} lists {name} {len(versions)} times")
            version = versions[0] if versions else None
        elif base == "package-lock.json":
            packages = json.loads(text).get("packages", {})
            entry = packages.get(f"node_modules/{name}") if isinstance(packages, dict) else None
            version = entry.get("version") if isinstance(entry, dict) else None
        else:
            raise UnreadableError(f"{path} isn't a lockfile the rule can read")
    except (UnicodeDecodeError, tomllib.TOMLDecodeError, json.JSONDecodeError, AttributeError) as e:
        raise UnreadableError(f"{path} can't be parsed: {e}") from e
    if version is not None and not isinstance(version, str):
        raise UnreadableError(f"{path}'s version of {name} isn't text")
    return version


# --- Manifests (design D5) ------------------------------------------------------------------------

_REQUIREMENT = re.compile(
    r"\s*(?P<name>[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)\s*(?P<extras>\[[^\]]*\])?"
    r"\s*(?P<spec>[^;@]*?)\s*(?P<marker>;.*)?\Z"
)
_PYTHON_SPECIFIER = re.compile(r"[0-9A-Za-z.*<>=!~, +]*\Z")
_NPM_RANGE = re.compile(r"[0-9A-Za-z.*^~<>=| +-]*\Z")
_NPM_SECTIONS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


@dataclass(frozen=True)
class Move:
    """One named dependency's version specifier changing in a manifest (design D4)."""

    name: str
    old: str
    new: str
    python: bool
    """Whether it's a Python requirement, whose name compares as PEP 503 does."""

    def of(self, name: str) -> bool:
        return self.name == (normalise(name) if self.python else name)


def _requirement(entry: str) -> tuple[str, str, str, str]:
    match = _REQUIREMENT.match(entry)
    if match is None:
        raise UnreadableError(f"{entry!r} isn't a name and a version specifier")
    marker = re.sub(r"\s+", " ", match.group("marker") or "")
    return normalise(match.group("name")), match.group("extras") or "", match.group("spec"), marker


def _python_entry(before: object, after: object, named: set[str]) -> Move | None:
    if before == after:
        return None
    if not isinstance(before, str) or not isinstance(after, str):
        raise UnreadableError(f"{after!r} isn't a requirement string")
    old, new = _requirement(before), _requirement(after)
    if (old[0], old[1], old[3]) != (new[0], new[1], new[3]):
        raise UnreadableError(f"{before!r} became {after!r}: more than its version changed")
    if new[0] not in named:
        raise UnreadableError(f"{new[0]}'s version changed, but Dependabot doesn't name it")
    if not _PYTHON_SPECIFIER.match(new[2]):
        raise UnreadableError(f"{after!r} isn't a version specifier")
    return Move(new[0], old[2], new[2], python=True)


def _python_lists(document: dict[str, object]) -> dict[str, object]:
    """Take the dependency lists out of a parsed pyproject.toml, keyed by where they were."""
    lists: dict[str, object] = {}
    project = document.get("project")
    if isinstance(project, dict):
        if "dependencies" in project:
            lists["project.dependencies"] = project.pop("dependencies")
        optional = project.get("optional-dependencies")
        if isinstance(optional, dict):
            for extra in list(optional):
                lists[f"project.optional-dependencies.{extra}"] = optional.pop(extra)
    build = document.get("build-system")
    if isinstance(build, dict) and "requires" in build:
        lists["build-system.requires"] = build.pop("requires")
    groups = document.get("dependency-groups")
    if isinstance(groups, dict):
        for group in list(groups):
            lists[f"dependency-groups.{group}"] = groups.pop(group)
    return lists


def _pyproject(before: bytes, after: bytes, named: set[str]) -> list[Move]:
    try:
        old, new = tomllib.loads(before.decode()), tomllib.loads(after.decode())
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise UnreadableError(f"it can't be parsed: {error}") from error
    old_lists, new_lists = _python_lists(old), _python_lists(new)
    if old != new:
        raise UnreadableError("more than its dependency lists changed")
    if set(old_lists) != set(new_lists):
        raise UnreadableError("a dependency list was added or removed")
    python_named = {normalise(name) for name in named}
    moves = []
    for where, old_list in old_lists.items():
        new_list = new_lists[where]
        if not isinstance(old_list, list) or not isinstance(new_list, list):
            raise UnreadableError(f"{where} isn't a list")
        if len(old_list) != len(new_list):
            raise UnreadableError(f"{where} gained or lost a dependency")
        for a, b in zip(old_list, new_list, strict=True):
            move = _python_entry(a, b, python_named)
            if move is not None:
                moves.append(move)
    return moves


def _package_json(before: bytes, after: bytes, named: set[str]) -> list[Move]:
    try:
        old, new = json.loads(before), json.loads(after)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise UnreadableError(f"it can't be parsed: {error}") from error
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise UnreadableError("it isn't an object")
    old_sections = {s: old.pop(s) for s in _NPM_SECTIONS if s in old}
    new_sections = {s: new.pop(s) for s in _NPM_SECTIONS if s in new}
    if old != new:
        raise UnreadableError("more than its dependencies changed")
    if set(old_sections) != set(new_sections):
        raise UnreadableError("a dependency section was added or removed")
    moves = []
    for section, old_deps in old_sections.items():
        new_deps = new_sections[section]
        if not isinstance(old_deps, dict) or not isinstance(new_deps, dict):
            raise UnreadableError(f"{section} isn't an object")
        if set(old_deps) != set(new_deps):
            raise UnreadableError(f"{section} gained or lost a dependency")
        for name, value in new_deps.items():
            if old_deps[name] == value:
                continue
            if name not in named:
                raise UnreadableError(f"{name}'s version changed, but Dependabot doesn't name it")
            if not isinstance(value, str) or not _NPM_RANGE.match(value):
                raise UnreadableError(f"{name}'s new value {value!r} isn't a version range")
            old_value = old_deps[name]
            if not isinstance(old_value, str):
                raise UnreadableError(f"{name}'s old value {old_value!r} isn't a version range")
            moves.append(Move(name, old_value, value, python=False))
    return moves


def versions_only(path: str, before: bytes, after: bytes, named: Iterable[str]) -> list[Move]:
    """Raise UnreadableError unless the manifest's only change is named dependencies' versions;
    return those changes."""
    names = set(named)
    base = PurePosixPath(path).name
    if base == "pyproject.toml":
        return _pyproject(before, after, names)
    if base == "package.json":
        return _package_json(before, after, names)
    raise UnreadableError("the rule has no parser for this manifest")


def describe(updates: Sequence[Update]) -> str:
    return ", ".join(f"{u.name} {u.version} ({u.kind or 'no update-type'})" for u in updates)


# --- The conditions' logic, over a pull request auto_merge.py reads (design D2-D5) ----------------


def _account(user: object) -> tuple[object, object, object]:
    if not isinstance(user, dict):
        return None, None, None
    return user.get("login"), user.get("id"), user.get("type")


def commit_problems(item: Mapping[str, object]) -> list[str]:
    """What makes one commit other than Dependabot's, committed and signed by GitHub (D2). Its
    sign-off is auto_merge.py's to read, as on every path."""
    sha = str(item.get("sha", "?"))[:7]
    problems = []
    login, number, kind = _account(item.get("author"))
    if number != DEPENDABOT_ID or kind != "Bot":
        problems.append(f"{sha}'s author is {login or 'unreadable'}, not Dependabot")
    login, number, _ = _account(item.get("committer"))
    if number != WEB_FLOW_ID:
        problems.append(f"{sha}'s committer is {login or 'unreadable'}, not GitHub (web-flow)")
    commit = item.get("commit")
    verification = commit.get("verification") if isinstance(commit, dict) else None
    if not isinstance(verification, dict) or verification.get("verified") is not True:
        problems.append(f"{sha} isn't verified as signed by GitHub")
    return problems


def started(pr: PullRequest) -> Result:
    """Every pull_request run for the head started by an account `dependabot.pushers` lists, a
    re-run by one of the org's re-runners aside (D3; merge-app-reruns-and-actions D1)."""
    runs = [
        _dict(run, "workflow run")
        for run in get_all(
            pr.gh,
            f"repos/{pr.full}/actions/runs?head_sha={pr.head}&event=pull_request",
            "workflow_runs",
        )
    ]
    if not runs:
        return False, (
            f"no workflow ran for {pr.head[:7]} from a pull request event, so who started it "
            "can't be read"
        )
    allowed = pr.rules.dependabot.pushers
    ok, saw = auto_merge_runs.started(runs, allowed, pr.rules.rerunners, pr.head, "Dependabot")
    if not ok:
        saw += f" ({', '.join(allowed)})"
    return ok, saw


def _lockfile_move(pr: PullRequest, name: str) -> tuple[str, str] | None:
    """The version ``name`` moves from and to in the changed lockfiles, or None when none moves it
    (D4)."""
    found: set[tuple[str, str]] = set()
    for file in pr.files:
        path = _text(file.get("filename"), "filename")
        if not pr.rules.dependabot.is_lockfile(path):
            continue
        old = lockfile_version(path, pr.show(pr.base, path), name)
        new = lockfile_version(path, pr.show(pr.head, path), name)
        if old is not None and new is not None and old != new:
            found.add((old, new))
    if len(found) > 1:
        raise UnreadableError(f"the lockfiles move {name} differently: {sorted(found)}")
    return found.pop() if found else None


def _specifier_moves(pr: PullRequest, name: str) -> list[Move]:
    """Every changed manifest's specifier changes for ``name`` (dependabot-update-type D4)."""
    moves: list[Move] = []
    for file in pr.files:
        path = _text(file.get("filename"), "filename")
        if not pr.rules.dependabot.is_manifest(path) or file.get("status") != "modified":
            continue
        before, after = pr.show(pr.base, path), pr.show(pr.head, path)
        if before is None or after is None:
            raise UnreadableError(f"{path} isn't there at both the merge base and the head")
        named = (u.name for u in pr.updates)
        moves.extend(m for m in versions_only(path, before, after, named) if m.of(name))
    return moves


def _judge(pr: PullRequest, named: Update) -> tuple[str, str | None]:
    """What one named dependency's update was seen as, and why it doesn't qualify, or None."""
    import auto_merge_actions  # it imports this module

    allowed = pr.rules.dependabot.updates
    pins = [m for m in pr.actions.moves if m.new.repository == named.name]
    if pins:  # an action, read from its pins (merge-app-reruns-and-actions design D4, D5)
        return auto_merge_actions.judge(pr, named, pins, allowed)
    lock = _lockfile_move(pr, named.name)
    if named.kind is not None:
        if lock is None:
            raise UnreadableError(f"{named.name}'s versions can't be read from a changed lockfile")
        old, new = lock
        kind = update_kind(old, new)
        seen = f"{named.name} {old} to {new} ({kind})"
        if new != named.version:
            return seen, f"{named.name}: the lockfile says {new}, Dependabot says {named.version}"
        if kind != named.kind:
            return seen, f"{named.name} {old} to {new} is {kind}, Dependabot says {named.kind}"
        if kind not in allowed:
            return seen, f"{named.name} {old} to {new} is a {kind} update"
        return seen, None
    # No update-type: every source of versions counts, the largest move wins (design D2, D3).
    moves = [] if lock is None else [(f"{lock[0]} to {lock[1]}", update_kind(*lock))]
    for move in _specifier_moves(pr, named.name):
        kind_of = specifier_kind(move.old, move.new)
        if kind_of is not None:
            moves.append((f"{move.old!r} to {move.new!r}", kind_of))
            if lock is None and named.version not in _bounds(move.new).values():
                return f"{named.name} {move.old!r} to {move.new!r}", (
                    f"{named.name}: the requirement says {move.new!r}, Dependabot says "
                    f"{named.version}"
                )
    if not moves:
        raise UnreadableError(
            f"Dependabot gives no update-type for {named.name}, and no changed lockfile or "
            "manifest moves its version"
        )
    kind = min((k for _, k in moves), key=UPDATE_TYPES.index)
    seen = f"{named.name} {', '.join(sorted({m for m, _ in moves}))} ({kind}, no update-type)"
    if lock is not None and lock[1] != named.version:
        return seen, f"{named.name}: the lockfile says {lock[1]}, Dependabot says {named.version}"
    if kind not in allowed:
        return seen, f"{named.name} {', '.join(sorted({m for m, _ in moves}))} is a {kind} update"
    return seen, None


def update(pr: PullRequest) -> Result:
    """Every named dependency's update is one `dependabot.updates` lists, by its versions, and
    agrees with Dependabot's own update type when it gives one (D4; owner, 2026-12-01: 0.y = minor;
    dependabot-update-type D2, D3)."""
    allowed = pr.rules.dependabot.updates
    seen, problems = [], []
    try:
        for named in pr.updates:
            saw, problem = _judge(pr, named)
            seen.append(saw)
            if problem is not None:
                problems.append(problem)
    except UnreadableError as error:
        return False, f"the update can't be read: {error}"
    if problems:
        return False, "; ".join(problems)
    return True, "; ".join(seen) + f" (allowed: {', '.join(allowed) or 'none'})"


def manifest_results(pr: PullRequest) -> dict[str, str | None]:
    """Each changed manifest, and why it's more than named dependencies' versions, or None (D5).
    Kept on the pull request, so `protected` exempts only a manifest this proved (D7)."""
    found: dict[str, str | None] = {}
    for file in pr.files:
        path = _text(file.get("filename"), "filename")
        if not pr.rules.dependabot.is_manifest(path):
            continue
        if file.get("status") != "modified":
            found[path] = f"it's {file.get('status')}, not modified"
            continue
        try:
            before, after = pr.show(pr.base, path), pr.show(pr.head, path)
            if before is None or after is None:
                raise UnreadableError("it isn't there at both the merge base and the head")
            versions_only(path, before, after, (u.name for u in pr.updates))
        except UnreadableError as error:
            found[path] = str(error)
        else:
            found[path] = None
    return found


def versions_only_check(pr: PullRequest) -> Result:
    """Only manifests, lockfiles and Actions files change, each manifest only in named versions
    (D5), each Actions file only in named actions' pins (merge-app-reruns-and-actions D3)."""
    rules = pr.rules.dependabot
    problems = []
    lockfiles = 0
    for file in pr.files:
        path = _text(file.get("filename"), "filename")
        lockfiles += rules.is_lockfile(path)
        if not (rules.is_manifest(path) or rules.is_lockfile(path) or rules.is_actions(path)):
            problems.append(f"{path} is neither a manifest, a lockfile nor an Actions file")
    if problems:
        return False, "; ".join(problems[:10])
    try:
        named = describe(pr.updates)
    except UnreadableError as error:
        return False, f"the update can't be read: {error}"
    manifests, actions = pr.manifests, pr.actions
    problems.extend(f"{path}: {why}" for path, why in manifests.items() if why is not None)
    problems.extend(f"{path}: {why}" for path, why in sorted(actions.problems.items()))
    if problems:
        return False, "; ".join(problems[:10])
    pinned = (
        f"; {len(actions.proven)} Actions file(s) changed only in pins" if actions.proven else ""
    )
    return True, (
        f"{len(manifests)} manifest(s) changed only in the versions of {named}; "
        f"{lockfiles} lockfile(s){pinned}"
    )
