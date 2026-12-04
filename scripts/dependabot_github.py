"""GitHub as dependabot-issues reads and writes it: through `gh api`, with every write's fields
as JSON on stdin, never through a shell (dependabot-issues design D2). Split from
dependabot_issues.py to keep each file one review's read (dependabot-relink).
"""

import json
from collections.abc import Callable, Mapping
from typing import Any, NamedTuple

ORG = "troupe-run"
APP = "troupe-run-dependabot[bot]"


class ReadError(Exception):
    """Something a repository needs couldn't be read, so nothing is done in it."""


class GhResult(NamedTuple):
    code: int
    stdout: str
    stderr: str


# gh's arguments, and what to send on its stdin (a write's JSON body), if anything.
Gh = Callable[[list[str], str | None], GhResult]


def gh_json(gh: Gh, path: str, paginate: bool = False) -> Any:  # noqa: ANN401 (JSON)
    args = ["api", *(["--paginate", "--slurp"] if paginate else []), path]
    result = gh(args, None)
    if result.code != 0:
        raise ReadError(f"{path}: {result.stderr.strip() or f'gh exited {result.code}'}")
    try:
        loaded = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise ReadError(f"{path}: GitHub's answer isn't JSON") from None
    if paginate:
        if not isinstance(loaded, list) or not all(isinstance(page, list) for page in loaded):
            raise ReadError(f"{path}: GitHub's pages aren't lists")
        return [item for page in loaded for item in page]
    return loaded


def write(gh: Gh, method: str, path: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    result = gh(["api", "--method", method, path, "--input", "-"], json.dumps(payload))
    if result.code != 0:
        raise ReadError(f"{method} {path}: {result.stderr.strip() or f'gh exited {result.code}'}")
    try:
        answer = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise ReadError(f"{method} {path}: GitHub's answer isn't JSON") from None
    if not isinstance(answer, dict):
        raise ReadError(f"{method} {path}: GitHub's answer isn't an object")
    return answer


def comment(gh: Gh, base: str, issue: int, text: str) -> None:
    write(gh, "POST", f"{base}/issues/{issue}/comments", {"body": text})
