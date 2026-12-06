"""Route a pull request's plan: no plan, the member route with no approval, or the owner's route.

Usage (in .github/workflows/tofu-pr-plan.yml's `route` job, run from main's checkout, with the pull
request's merge commit fetched as git objects only):
    uv run --no-config --no-project --python 3.14 scripts/plan_route.py \
        --event "$GITHUB_EVENT_PATH" --repository "$GITHUB_REPOSITORY" --merge "$SHA" \
        --summary "$GITHUB_STEP_SUMMARY" >> "$GITHUB_OUTPUT"

Prints `plan`, `environment`, `sha` and `reasons` for $GITHUB_OUTPUT. Spec: ci-apply; design D2, D3
of plan-pr-members.

The member route (`plan-pr-member`, main-only, no approval) is for an org member's pull request from
a branch of this repository that changes nothing which runs with the credentials. A fork's pull
request isn't planned (owner, 2026-12-06): allowing it is a one-line change here, to make if outside
contributors arrive. Every other pull request that needs a plan takes the owner's route (`plan-pr`,
the owner approves each run), and the reasons say why. This reads the merge commit's diff and never
runs anything from it. Anything it can't read is an error: the job fails, and the workflow then
falls back to the owner's route.

The `.tf` patterns match text, not parsed HCL, so they err towards the owner's route. Two things
back them up: the credentials are ephemeral variables, which OpenTofu refuses outside provider
configuration, and the member route initialises with the provider lock read-only (design D4).

Standard library only: the job runs it without installing the project, on the supported Python
(spec: python-pin).
"""

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import plan_needed
import tofu

MEMBER_ENVIRONMENT = "plan-pr-member"
OWNER_ENVIRONMENT = "plan-pr"
MEMBER_ASSOCIATIONS = frozenset({"OWNER", "MEMBER"})
DEPENDABOT = "dependabot[bot]"

# What runs with the credentials, by path: the workflows, every script (the plan job runs them),
# a provider lock anywhere, the provider and backend configuration, and OpenTofu's JSON syntax,
# which the line patterns below don't read.
PROTECTED_DIRECTORIES = (".github/", "scripts/")
PROTECTED_FILES = frozenset({"tofu/providers.tf", "tofu/versions.tf"})
PROTECTED_NAMES = frozenset({".terraform.lock.hcl"})
PROTECTED_SUFFIXES = (".tf.json", ".tofu.json")
CONFIGURATION_SUFFIXES = (".tf", ".tofu")

# The variables CI supplies from the environment's secrets, by name (one list: tofu.SECRETS).
CREDENTIAL_VARIABLES = tuple(name.removeprefix("TF_VAR_") for name in tofu.SECRETS)

LOCAL_SOURCE = re.compile(r'\bsource\s*=\s*"\.\.?/')
LINE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r'\bdata\s*"external"'), 'adds a `data "external"`'),
    (re.compile(r'\bprovider\s*["=]'), "adds or points at a provider"),
    (re.compile(r"\brequired_providers\b"), "changes `required_providers`"),
    (re.compile(r"\bnonsensitive\s*\("), "adds `nonsensitive(`"),
    (
        re.compile(r"\b(?:" + "|".join(re.escape(n) for n in CREDENTIAL_VARIABLES) + r")\b"),
        "names a credential variable",
    ),
)
SOURCE = re.compile(r"\bsource\s*=")


@dataclass(frozen=True)
class Event:
    association: str
    head_repository: str
    repository: str
    draft: bool
    login: str


@dataclass(frozen=True)
class Route:
    plan: bool
    environment: str
    reasons: tuple[str, ...]


def protected_path(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return (
        path.startswith(PROTECTED_DIRECTORIES)
        or path in PROTECTED_FILES
        or name in PROTECTED_NAMES
        or path.endswith(PROTECTED_SUFFIXES)
    )


def added_lines(diff: str) -> Iterable[tuple[str, str]]:
    """Each (path, line) a `git diff` adds to an OpenTofu configuration file."""
    path = ""
    for line in diff.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            path = target[2:] if target.startswith("b/") else ""
        elif line.startswith("+") and path.endswith(CONFIGURATION_SUFFIXES):
            yield path, line[1:]


def line_reasons(path: str, line: str) -> list[str]:
    found = [f"`{path}` {why}" for pattern, why in LINE_PATTERNS if pattern.search(line)]
    if SOURCE.search(line) and not LOCAL_SOURCE.search(line):
        found.append(f"`{path}` adds a source that isn't a local path")
    return found


def route(event: Event, paths: Sequence[str], diff: str) -> Route:
    changed = [path for path in paths if path.strip()]
    if event.draft or event.login == DEPENDABOT or not plan_needed.plan_needed(changed):
        return Route(plan=False, environment=OWNER_ENVIRONMENT, reasons=())
    if event.head_repository != event.repository:
        fork = f"a fork (`{event.head_repository or 'unknown'}`): forks aren't planned"
        return Route(plan=False, environment=OWNER_ENVIRONMENT, reasons=(fork,))
    reasons: list[str] = []
    if event.association not in MEMBER_ASSOCIATIONS:
        reasons.append(f"the author isn't a member (association `{event.association or 'none'}`)")
    reasons += [
        f"changes `{path}`, which runs with the credentials"
        for path in changed
        if protected_path(path)
    ]
    for path, line in added_lines(diff):
        for reason in line_reasons(path, line):
            if reason not in reasons:
                reasons.append(reason)
    environment = OWNER_ENVIRONMENT if reasons else MEMBER_ENVIRONMENT
    return Route(plan=True, environment=environment, reasons=tuple(reasons))


def read_event(path: Path, repository: str) -> Event:
    pull = json.loads(path.read_text(encoding="utf-8"))["pull_request"]
    head = pull["head"]["repo"] or {}
    return Event(
        association=str(pull["author_association"]),
        head_repository=str(head.get("full_name") or ""),
        repository=repository,
        draft=bool(pull["draft"]),
        login=str(pull["user"]["login"]),
    )


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def summary(result: Route, sha: str) -> str:
    if not result.plan:
        why = (
            result.reasons[0]
            if result.reasons
            else "a draft, Dependabot's, or nothing OpenTofu reads"
        )
        return f"### Pull request plan\n\nNo plan: {why}.\n"
    if result.environment == MEMBER_ENVIRONMENT:
        return (
            f"### Pull request plan\n\nThe member route (`{MEMBER_ENVIRONMENT}`): a member's"
            f" pull request from this repository that changes nothing which runs with the"
            f" credentials. Planning {sha[:12]} with no approval.\n"
        )
    lines = "".join(f"- {reason}\n" for reason in result.reasons)
    return (
        f"### Pull request plan\n\nThe owner's route (`{OWNER_ENVIRONMENT}`): the plan waits"
        f" for the owner's approval, because:\n\n{lines}"
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--event", type=Path, required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--merge", required=True, help="the pull request's merge commit")
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        event = read_event(args.event, args.repository)
        sha = git("rev-parse", "--verify", f"{args.merge}^{{commit}}").strip()
        base = f"{sha}^1"
        paths = git("diff", "--no-renames", "--name-only", base, sha).splitlines()
        diff = git("diff", "--no-renames", "-U0", base, sha, "--", "*.tf", "*.tofu")
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else error
        print(
            f"::error::couldn't route the plan: {detail!r}. It waits for the owner's approval.",
            file=sys.stderr,
        )
        return 1
    result = route(event, paths, diff)
    with args.summary.open("a", encoding="utf-8") as out:
        out.write(summary(result, sha))
    print(f"plan={'true' if result.plan else 'false'}")
    print(f"environment={result.environment}")
    print(f"sha={sha}")
    print(f"reasons={'; '.join(result.reasons)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
