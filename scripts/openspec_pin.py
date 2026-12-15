"""Notices when guard.yml's OpenSpec pin falls behind npm's latest release (spec:
dependency-updates; #577).

Usage:
    uv run scripts/openspec_pin.py [--repository troupe-run/infrastructure] [--github-output <path>]

Dependabot reads no workflow `env` value, so it never proposes a move of `OPENSPEC_VERSION` in
.github/workflows/guard.yml. Each week this reads the pin and the `latest` version npm's registry
gives for @fission-ai/openspec, and keeps one "OpenSpec pin is behind" issue in the repository it
runs in: opened when the pin is behind, its body replaced when either version changes, and closed
when the pin catches up (openspec-2-4-1 design D1). It never moves the pin: a move follows "Moving
the OpenSpec version" in docs/tool-versions.md. A pin behind isn't a failure, since the issue
is the report. It exits 2, touching no issue, when it can't read the pin, the registry's answer or
the issues (D5).

Outside GitHub Actions it only reads, and prints what it would do to the issue.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, Protocol

ROOT = Path(__file__).resolve().parent.parent
PIN_PATH = ".github/workflows/guard.yml"
PACKAGE = "@fission-ai/openspec"
REGISTRY_URL = "https://registry.npmjs.org/@fission-ai%2Fopenspec/latest"
RELEASES_URL = "https://github.com/Fission-AI/OpenSpec/releases"
PROCEDURE_URL = (
    "https://github.com/troupe-run/infrastructure/blob/main/docs/tool-versions.md"
    "#moving-the-openspec-version"
)
TITLE = "OpenSpec pin is behind"
LABEL = "dependencies"
# How the REST API names the workflow's own token as an issue's author.
AUTHOR = "github-actions[bot]"
TIMEOUT_SECONDS = 30

# As scripts/openspec_pinned.py reads it in the repositories guard.yml is delivered to (design D5).
PIN_LINE = re.compile(r"^\s*OPENSPEC_VERSION:(.*)$")
EXACT_VERSION = re.compile(r"\d+\.\d+\.\d+")


class ReadError(Exception):
    """Something the run depends on couldn't be read or done, so it acts on nothing further."""


class GhResult(NamedTuple):
    code: int
    stdout: str
    stderr: str


Gh = Callable[[list[str], str | None], GhResult]
Fetch = Callable[[str], bytes]


@dataclass(frozen=True)
class Issue:
    number: int
    body: str


@dataclass(frozen=True)
class Outcome:
    action: str  # opened, updated, unchanged, closed or none
    url: str | None


# --- The two versions ---------------------------------------------------------------------------


def _pin_value(raw: str) -> str:
    value = re.sub(r"\s+#.*$", "", raw).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def read_pin(text: str) -> str:
    """The exact version guard.yml's text pins, or ReadError naming the file and what it found."""
    values = [
        _pin_value(match.group(1))
        for line in text.splitlines()
        if (match := PIN_LINE.match(line)) is not None
    ]
    if len(values) != 1:
        found = "none" if not values else ", ".join(repr(v) for v in values)
        raise ReadError(
            f"{PIN_PATH} must set OPENSPEC_VERSION exactly once; it sets it {len(values)} times "
            f"({found})."
        )
    if EXACT_VERSION.fullmatch(values[0]) is None:
        raise ReadError(
            f"{PIN_PATH} sets OPENSPEC_VERSION to {values[0]!r}, which isn't an exact version "
            "(<major>.<minor>.<patch>)."
        )
    return values[0]


def parse_latest(raw: bytes) -> str:
    """The exact version in the registry's answer for the package, or ReadError."""
    try:
        loaded = json.loads(raw)
    except ValueError:
        raise ReadError(f"{REGISTRY_URL}'s answer isn't JSON.") from None
    if not isinstance(loaded, dict):
        raise ReadError(f"{REGISTRY_URL}'s answer isn't a JSON object.")
    if loaded.get("name") != PACKAGE:
        raise ReadError(f"{REGISTRY_URL}'s answer names {loaded.get('name')!r}, not {PACKAGE!r}.")
    version = loaded.get("version")
    if not isinstance(version, str) or EXACT_VERSION.fullmatch(version) is None:
        raise ReadError(
            f"{REGISTRY_URL} gives the latest version as {version!r}, which isn't an exact "
            "version (<major>.<minor>.<patch>)."
        )
    return version


def _urlopen(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        body: bytes = response.read()
    return body


def fetch_latest(fetch: Fetch = _urlopen) -> str:
    try:
        raw = fetch(REGISTRY_URL)
    except (OSError, ValueError) as error:  # URLError, HTTPError and timeouts are OSErrors.
        raise ReadError(f"couldn't read {REGISTRY_URL}: {error}") from None
    return parse_latest(raw)


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def is_behind(pin: str, latest: str) -> bool:
    return _key(latest) > _key(pin)


# --- The issue ----------------------------------------------------------------------------------


def issue_body(pin: str, latest: str) -> str:
    return "\n".join(
        [
            f"`{PIN_PATH}` pins OpenSpec **{pin}** (`OPENSPEC_VERSION`), and npm's latest "
            f"`{PACKAGE}` is **{latest}**. Dependabot doesn't read a workflow's `env`, so this "
            "check says so instead (spec: dependency-updates).",
            "",
            f"What changed since {pin}: {RELEASES_URL}",
            "",
            f'To move the pin, follow ["Moving the OpenSpec version"]({PROCEDURE_URL}) in '
            "`docs/tool-versions.md`. In short:",
            "",
            f"1. In a scratch copy of each governed repository's `main`, run `openspec update` and "
            f"`openspec init --scope project --tools claude` at {latest}, and read the whole diff "
            "first: an update can change more than the skills' version stamp.",
            f"2. Run `openspec validate --all --strict` at {latest} over each governed "
            "repository's `main`, and over each open pull request that touches `openspec/`.",
            f"3. Move the pin to {latest} by pull request here, with this repository's skills "
            "regenerated in it. The delivery takes both to every governed repository's `main`.",
            "4. Open a small pull request in each repository for anything step 1's diff changes "
            "outside the delivered files, such as a new `.claude/skills/` link.",
            "",
            "This issue is kept by `.github/workflows/openspec-pin.yml`, weekly: its body is "
            "replaced when either version changes, and it's closed when the pin catches up.",
        ]
    )


class Issues(Protocol):
    """The one tracking issue."""

    def find_open(self) -> Issue | None: ...
    def create(self, body: str) -> str: ...
    def edit(self, number: int, body: str) -> None: ...
    def close(self, number: int, comment: str) -> None: ...


def upkeep(pin: str, latest: str, issues: Issues) -> Outcome:
    """Open, update or close the tracking issue. The outcome carries the URL of an issue it
    opened."""
    found = issues.find_open()
    if not is_behind(pin, latest):
        if found is None:
            return Outcome("none", None)
        issues.close(
            found.number,
            f"`{PIN_PATH}` pins OpenSpec {pin}, and npm's latest `{PACKAGE}` is {latest}: the pin "
            "has caught up.",
        )
        return Outcome("closed", None)
    body = issue_body(pin, latest)
    if found is None:
        return Outcome("opened", issues.create(body))
    if found.body == body:
        return Outcome("unchanged", None)
    issues.edit(found.number, body)
    return Outcome("updated", None)


def _gh(args: list[str], stdin: str | None = None) -> GhResult:
    result = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True, check=False
    )  # fmt: skip
    return GhResult(result.returncode, result.stdout, result.stderr)


class GhIssues:
    """The tracking issue through the gh CLI, with the token the workflow gives it."""

    def __init__(self, gh: Gh, repository: str) -> None:
        self.gh = gh
        self.repository = repository

    def _run(self, args: list[str], stdin: str | None = None) -> str:
        result = self.gh(args, stdin)
        if result.code != 0:
            raise ReadError(f"gh {' '.join(args[:2])} failed: {result.stderr.strip()}")
        return result.stdout

    def find_open(self) -> Issue | None:
        """The lowest-numbered open issue the workflow's token opened, titled TITLE with LABEL. Read
        from the REST issues list, which reads issues directly: `gh issue list` reads GitHub's
        search index, which lags, so a run soon after another could miss the issue it opened
        (#482)."""
        path = f"repos/{self.repository}/issues?state=open&labels={LABEL}&per_page=100"
        stdout = self._run(["api", "--paginate", "--slurp", path])
        unreadable = ReadError(f"couldn't read the open issues of {self.repository}.")
        try:
            pages = json.loads(stdout)
        except ValueError:
            raise unreadable from None
        if not isinstance(pages, list) or not all(isinstance(page, list) for page in pages):
            raise unreadable
        matches: list[Issue] = []
        for item in (item for page in pages for item in page):
            try:
                if (
                    "pull_request" in item
                    or item["title"] != TITLE
                    or item["user"]["login"] != AUTHOR
                ):
                    continue
                matches.append(Issue(int(item["number"]), str(item.get("body") or "")))
            except ValueError, TypeError, KeyError, AttributeError:
                raise unreadable from None
        matches.sort(key=lambda issue: issue.number)
        return matches[0] if matches else None

    def create(self, body: str) -> str:
        args = ["issue", "create", "-R", self.repository, "--title", TITLE, "--label", LABEL,
                "--body-file", "-"]  # fmt: skip
        url = self._run(args, body).strip()
        if (
            re.fullmatch(rf"https://github\.com/{re.escape(self.repository)}/issues/[0-9]+", url)
            is None
        ):
            raise ReadError(
                f"gh issue create gave {url!r}, which isn't an issue in {self.repository}."
            )
        return url

    def edit(self, number: int, body: str) -> None:
        self._run(["issue", "edit", str(number), "-R", self.repository, "--body-file", "-"], body)

    def close(self, number: int, comment: str) -> None:
        self._run(["issue", "close", str(number), "-R", self.repository, "--comment", comment])


class DryRunIssues:
    """Reads the issue through GhIssues, and prints each change instead of making it."""

    def __init__(self, reader: GhIssues) -> None:
        self.reader = reader

    def find_open(self) -> Issue | None:
        return self.reader.find_open()

    def create(self, body: str) -> str:
        print(f'openspec-pin: would open "{TITLE}" in {self.reader.repository}:\n{body}')
        return ""

    def edit(self, number: int, body: str) -> None:
        print(f"openspec-pin: would replace the body of #{number}:\n{body}")

    def close(self, number: int, comment: str) -> None:
        print(f"openspec-pin: would close #{number}: {comment}")


# --- The command --------------------------------------------------------------------------------


def main(
    argv: Sequence[str] | None = None,
    *,
    env: Mapping[str, str] = os.environ,
    fetch: Fetch = _urlopen,
    gh: Gh = _gh,
    root: Path = ROOT,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repository", default="troupe-run/infrastructure")
    parser.add_argument("--github-output", default="")
    args = parser.parse_args(argv)
    live = env.get("GITHUB_ACTIONS") == "true"
    try:
        try:
            text = (root / PIN_PATH).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise ReadError(f"couldn't read {PIN_PATH}: {error}") from None
        pin = read_pin(text)
        latest = fetch_latest(fetch)
        reader = GhIssues(gh, args.repository)
        issues: Issues = reader if live else DryRunIssues(reader)
        outcome = upkeep(pin, latest, issues)
    except ReadError as error:
        print(f"openspec-pin: {error} Nothing was changed.")
        return 2
    state = "behind" if is_behind(pin, latest) else "current"
    mode = "" if live else " (a dry run outside GitHub Actions, so nothing was changed)"
    print(f"openspec-pin: the pin is {pin} and npm's latest is {latest}, so it's {state}.")
    print(f"openspec-pin: the issue: {outcome.action}{mode}.")
    if live and outcome.url and args.github_output:
        with Path(args.github_output).open("a", encoding="utf-8") as output:
            output.write(f"issue-url={outcome.url}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
