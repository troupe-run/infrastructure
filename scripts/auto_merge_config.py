"""auto-merge.toml: the safe-PR rule's settings, read strictly (spec: auto-merge, "The rule's
settings live in one config file"; auto-merge design D4). Split from auto_merge.py to keep each file
short enough to review in one read (merge-app-tests-and-scripts); auto_merge re-exports what it
defines.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from auto_merge_dependabot import UPDATE_TYPES, DependabotRules
from auto_merge_github import AutoMergeError
from quality_gates import LANGUAGES, excluded

CONFIG_NAME = "auto-merge.toml"
REPOSITORIES = ("troupe", "infrastructure", "website", "claude-plugins")
"""The governed repositories auto-merge judges, each needing its own table in the config."""
LIMIT_KEYS = (
    "max_lines",
    "max_test_lines",
    "max_files",
    "max_function_complexity",
    "max_complexity_increase",
)
LIST_KEYS = (
    "generated",
    "prose",
    "tests",
    "complexity_exclude",
    "languages",
    "protected",
    "rerunners",
)
GLOB = re.compile(r"[*?\[]")
"""A pattern character: an `unprotected` entry without one is a literal path (design D3)."""
DEPENDABOT_KEYS = ("updates", "manifests", "lockfiles", "pushers", "actions")
TYPED_KEYS = ("generated", "prose")
"""Exclusions, each of which must name a kind of file (limits-exclude-by-kind D1)."""
KIND = re.compile(r"[^/*?\[\]]+|.*[*?\]][^/*?\[\]]*\.[A-Za-z0-9]+")
"""A glob's last segment that names a kind: a file name with no pattern character, or a suffix
after its last one (`*.json`, `tsconfig*.json`). Never `**`, `*`, `test_*` or `*.*`."""


# --- Config (design D4) ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Limits:
    max_lines: int
    max_test_lines: int
    max_files: int
    max_function_complexity: int
    max_complexity_increase: int


@dataclass(frozen=True)
class Rules:
    """One repository's rule settings: the defaults, with its own table applied."""

    limits: Limits
    generated: tuple[str, ...]
    prose: tuple[str, ...]
    complexity_exclude: tuple[str, ...]
    languages: tuple[str, ...]
    protected: tuple[str, ...]
    dependabot: DependabotRules
    own_protected: tuple[str, ...] = ()
    """The repository's own entries, which `protected` holds too: a proven Actions file is exempt
    from the defaults' entries only (merge-app-reruns-and-actions design D6)."""
    rerunners: tuple[str, ...] = ()
    """The org's own accounts whose re-run of a head's run isn't a push (design D1)."""
    tests: tuple[str, ...] = ()
    """Test files, whose lines don't count toward `max_lines` (merge-app-tests-and-scripts D1)."""
    unprotected: tuple[str, ...] = ()
    """Paths the repository's own entries don't protect; a default entry still does (D3)."""
    lockfiles: tuple[tuple[str, str], ...] = ()
    """Each lock or state file's name and the glob its owner's name matches: generated only beside
    its owner (limits-exclude-by-kind D3)."""

    @property
    def default_protected(self) -> tuple[str, ...]:
        """The defaults' entries: `protected` holds them first, then the repository's own."""
        return self.protected[: len(self.protected) - len(self.own_protected)]

    def is_generated(self, path: str) -> bool:
        return excluded(path, self.generated)

    def lock_owner(self, path: str) -> str | None:
        """The glob a lock or state file's owner matches, or None for any other file."""
        name = path.rsplit("/", 1)[-1]
        return next((owner for lock, owner in self.lockfiles if lock == name), None)

    def is_prose(self, path: str) -> bool:
        return excluded(path, self.prose)

    def is_test(self, path: str) -> bool:
        return excluded(path, self.tests)

    def is_protected(self, path: str, entries: Sequence[str] | None = None) -> bool:
        """Whether any of `entries` (default: every protected entry) protects `path`. A path the
        repository's `unprotected` list names is lifted from its own entries only (design D3)."""
        defaults = set(self.default_protected)
        lifted = excluded(path, self.unprotected)
        return any(
            excluded(path, (entry,)) and (entry in defaults or not lifted)
            for entry in (self.protected if entries is None else entries)
        )


@dataclass(frozen=True)
class Config:
    repositories: Mapping[str, Rules]
    dependabot: DependabotRules


def _where(table: str, key: str) -> str:
    return f"{table}.{key}" if table else key


def _keys(
    table: Mapping[str, object], where: str, allowed: Sequence[str], required: Iterable[str]
) -> None:
    unknown = sorted(set(table) - set(allowed))
    if unknown:
        raise AutoMergeError(
            f"{CONFIG_NAME}: unknown key `{_where(where, unknown[0])}`. "
            f"`[{where or 'top level'}]` takes: {', '.join(allowed)}."
        )
    for key in required:
        if key not in table:
            raise AutoMergeError(f"{CONFIG_NAME}: `{_where(where, key)}` is required.")


def _limit(table: Mapping[str, object], where: str, key: str) -> int:
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AutoMergeError(
            f"{CONFIG_NAME}: `{_where(where, key)}` must be a whole number, 0 or more, "
            f"not {value!r}."
        )
    return value


def _strings(
    table: Mapping[str, object], where: str, key: str, choices: Sequence[str] | None = None
) -> tuple[str, ...]:
    value = table[key]
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise AutoMergeError(f"{CONFIG_NAME}: `{_where(where, key)}` must be a list of strings.")
    for item in value:
        if choices is not None and item not in choices:
            raise AutoMergeError(
                f"{CONFIG_NAME}: `{_where(where, key)}` can't hold {item!r}. "
                f"Valid: {', '.join(choices)}."
            )
    return tuple(value)


def _typed(table: Mapping[str, object], where: str, key: str) -> tuple[str, ...]:
    """An exclusion list, each glob naming a kind of file, never a bare folder (D1)."""
    globs = _strings(table, where, key)
    for glob in globs:
        if not KIND.fullmatch(glob.rsplit("/", 1)[-1]):
            raise AutoMergeError(
                f"{CONFIG_NAME}: `{_where(where, key)}` can't hold {glob!r}: an exclusion names a "
                "suffix or a file name in its last part, such as `**/fixtures/**/*.json`, so code "
                "in a folder it names still counts."
            )
    return globs


def _lockfiles(defaults: Mapping[str, object]) -> tuple[tuple[str, str], ...]:
    """`[defaults.lockfiles]`: each lock or state file's name, and its owner's, both kinds (D3)."""
    table = _table(defaults, "defaults", "lockfiles")
    for name, owner in table.items():
        where = f"defaults.lockfiles.{name}"
        if GLOB.search(name) or "/" in name or not isinstance(owner, str) or "/" in owner:
            raise AutoMergeError(
                f"{CONFIG_NAME}: `{where}` must be a file name, given its owner's name or glob "
                f"in the same folder, not {owner!r}."
            )
        if not KIND.fullmatch(owner):
            raise AutoMergeError(f"{CONFIG_NAME}: `{where}`'s owner {owner!r} names no kind.")
    return tuple((name, str(owner)) for name, owner in table.items())


def _table(table: Mapping[str, object], where: str, key: str) -> Mapping[str, object]:
    value = table[key]
    if not isinstance(value, dict):
        raise AutoMergeError(f"{CONFIG_NAME}: `{_where(where, key)}` must be a table.")
    return value


def parse_config(text: str) -> Config:
    """The config, from the text of auto-merge.toml."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise AutoMergeError(f"{CONFIG_NAME} isn't valid TOML: {error}.") from error
    tables = ("version", "defaults", "dependabot", "repositories")
    _keys(data, "", tables, tables)
    if data["version"] != 1:
        raise AutoMergeError(f"{CONFIG_NAME}: `version` must be 1, not {data['version']!r}.")

    defaults = _table(data, "", "defaults")
    every = (*LIMIT_KEYS, *LIST_KEYS, "lockfiles")
    _keys(defaults, "defaults", every, every)
    base_limits = {key: _limit(defaults, "defaults", key) for key in LIMIT_KEYS}
    languages = _strings(defaults, "defaults", "languages", tuple(LANGUAGES))
    generated, prose = (_typed(defaults, "defaults", key) for key in TYPED_KEYS)
    lockfiles = _lockfiles(defaults)

    bot = _table(data, "", "dependabot")
    _keys(bot, "dependabot", DEPENDABOT_KEYS, DEPENDABOT_KEYS)
    dependabot = DependabotRules(
        updates=_strings(bot, "dependabot", "updates", UPDATE_TYPES),
        manifests=_strings(bot, "dependabot", "manifests"),
        lockfiles=_strings(bot, "dependabot", "lockfiles"),
        pushers=_strings(bot, "dependabot", "pushers"),
        actions=_strings(bot, "dependabot", "actions"),
    )

    repositories = _table(data, "", "repositories")
    unknown = sorted(set(repositories) - set(REPOSITORIES))
    if unknown:
        raise AutoMergeError(
            f"{CONFIG_NAME}: unknown repository `repositories.{unknown[0]}`. "
            f"The governed repositories are: {', '.join(REPOSITORIES)}."
        )
    rules: dict[str, Rules] = {}
    for name in REPOSITORIES:
        if name not in repositories:
            raise AutoMergeError(
                f"{CONFIG_NAME}: `repositories.{name}` is missing. Every governed repository needs "
                f"its table, even an empty `[repositories.{name}]`, so none is judged by accident."
            )
        where = f"repositories.{name}"
        own = _table(repositories, "repositories", name)
        _keys(own, where, (*LIMIT_KEYS, "protected", "unprotected"), ())
        limits = {
            key: _limit(own, where, key) if key in own else base_limits[key] for key in LIMIT_KEYS
        }
        extra = _strings(own, where, "protected") if "protected" in own else ()
        lifted = _unprotected(own, where, _strings(defaults, "defaults", "protected"))
        rules[name] = Rules(
            limits=Limits(**limits),
            generated=generated,
            prose=prose,
            complexity_exclude=_strings(defaults, "defaults", "complexity_exclude"),
            languages=languages,
            protected=(*_strings(defaults, "defaults", "protected"), *extra),
            dependabot=dependabot,
            own_protected=extra,
            rerunners=_strings(defaults, "defaults", "rerunners"),
            tests=_strings(defaults, "defaults", "tests"),
            unprotected=lifted,
            lockfiles=lockfiles,
        )
    return Config(rules, dependabot)


def _unprotected(own: Mapping[str, object], where: str, defaults: Sequence[str]) -> tuple[str, ...]:
    """A repository's `unprotected` list: only beside its own `protected`, and never a literal
    path a default entry protects, which it couldn't lift (merge-app-tests-and-scripts D3)."""
    if "unprotected" not in own:
        return ()
    lifted = _strings(own, where, "unprotected")
    if "protected" not in own:
        raise AutoMergeError(
            f"{CONFIG_NAME}: `{where}.unprotected` lifts only the repository's own `protected` "
            f"entries, and `{where}` has none. Add its `protected` list or remove `unprotected`."
        )
    for path in lifted:
        hit = next((entry for entry in defaults if excluded(path, (entry,))), None)
        if not GLOB.search(path) and hit is not None:
            raise AutoMergeError(
                f"{CONFIG_NAME}: `{where}.unprotected` names `{path}`, which the default entry "
                f"`{hit}` protects; `unprotected` can't lift a default entry. Remove it."
            )
    return lifted


def read_config(root: Path) -> Config:
    """The config at the repository's root; a missing file is an error, never "no rules"."""
    try:
        text = (root / CONFIG_NAME).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise AutoMergeError(f"{CONFIG_NAME} is missing at {root}.") from None
    return parse_config(text)
