"""Route a pull request's plan: no plan, the member route with no approval, or the owner's route.

Usage (in .github/workflows/tofu-pr-plan.yml's `route` job, run from main's checkout, with the pull
request's merge commit fetched as git objects only):
    uv run --no-config --no-project --python 3.15 scripts/plan_route.py \
        --event "$GITHUB_EVENT_PATH" --repository "$GITHUB_REPOSITORY" --merge "$SHA" \
        --summary "$GITHUB_STEP_SUMMARY" >> "$GITHUB_OUTPUT"

Prints `plan`, `environment`, `sha` and `reasons` for $GITHUB_OUTPUT. Spec: pr-plan-routes; design
D2, D3 of plan-pr-members.

The member route (`plan-pr-member`, main-only, no approval) is for an org member's pull request from
a branch of this repository whose every change OpenTofu reads is a data file under tofu/ (`*.json`
or `*.yml`) that main's `.tf` code reads, and that leaves no symlink (owner, 2026-12-06: option B).
Any `.tf` change, override file, script, workflow or other file OpenTofu reads takes the owner's
route (`plan-pr`, the owner approves each run), and the reasons say why. It's an allowlist, not a
list of dangerous text: any `.tf` code can read the process environment, credentials included,
with `file("/proc/self/environ")` and print it in an error, so no pattern over HCL can be shown to
catch every way (design D3).

A fork's pull request isn't planned (owner, 2026-12-06): allowing it is a one-line change here, to
make if outside contributors arrive. This reads the merge commit's paths as git objects and never
runs anything from it. Paths are read NUL-separated (`-z`), so git never quotes them, and a path is
shown escaped, so a newline in one can't add a line to $GITHUB_OUTPUT. Anything it can't read is an
error: the job fails, and the workflow then falls back to the owner's route.

Standard library only: the job runs it without installing the project, on the supported Python
(spec: python-pin).
"""

import argparse
import json
import subprocess
import sys
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

import plan_needed

MEMBER_ENVIRONMENT = "plan-pr-member"
OWNER_ENVIRONMENT = "plan-pr"
MEMBER_ASSOCIATIONS = frozenset({"OWNER", "MEMBER"})
DEPENDABOT = "dependabot[bot]"

# The data files a member may change with no approval: under tofu/, read by main's `.tf` code.
# OpenTofu reads its JSON configuration syntax (`*.tf.json`, `*.tofu.json`) as code, and loads
# variable files (`*.tfvars.json`) on its own, ahead of the TF_VAR_ credentials: neither is data.
DATA_DIRECTORY = "tofu/"
DATA_SUFFIXES = (".json", ".yml")
OPENTOFU_JSON_SUFFIXES = (".tf.json", ".tofu.json", ".tfvars.json")
SYMLINK_MODE = "120000"
# Data under tofu/ that is the source of a file delivered to another repository, whose content runs
# there: each target's Claude settings, hooks included, and the plugin policy they're generated
# from (spec: claude-plugins). It takes the owner's route like the guard's other sources
# (plugin-settings-531 design D7). Directories end in /.
DELIVERED_SOURCES = ("tofu/claude-settings/", "tofu/claude-plugins.json")


@dataclass(frozen=True)
class Event:
    association: str
    head_repository: str
    repository: str
    draft: bool
    login: str
    head_sha: str = ""


@dataclass(frozen=True)
class Route:
    plan: bool
    environment: str
    reasons: tuple[str, ...]


def shown(path: str) -> str:
    """The path as a reason shows it: escaped when it holds anything but printable characters."""
    return path if path.isprintable() else json.dumps(path)[1:-1]


def member_data(path: str) -> bool:
    """A data file under tofu/ that a member may change with no approval. Nothing hidden: a
    segment starting `.`, such as OpenTofu's own `.terraform/`, isn't data main's code reads."""
    return (
        path.startswith(DATA_DIRECTORY)
        and path.endswith(DATA_SUFFIXES)
        and not path.endswith(OPENTOFU_JSON_SUFFIXES)
        and not any(segment.startswith(".") for segment in path.split("/"))
    )


def delivered_source(path: str) -> bool:
    """A data file under tofu/ that another repository runs once it's delivered."""
    return any(
        path.startswith(entry) if entry.endswith("/") else path == entry
        for entry in DELIVERED_SOURCES
    )


def route(event: Event, paths: Sequence[str], symlinks: Collection[str] = ()) -> Route:
    """Route by the changed paths and the paths the change leaves as symlinks."""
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
        f"changes `{shown(path)}`, which isn't a data file under `tofu/`"
        for path in changed
        if not plan_needed.never_read(path) and not member_data(path)
    ]
    reasons += [
        f"changes `{shown(path)}`, the source of a file delivered to another repository"
        for path in changed
        if member_data(path) and delivered_source(path)
    ]
    reasons += [f"makes `{shown(path)}` a symlink" for path in symlinks]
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
        head_sha=str(pull["head"]["sha"]),
    )


def git(*args: str) -> str:
    # Strict UTF-8: a path that isn't fails the routing, and so waits for the owner.
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout


def nul_separated(text: str) -> list[str]:
    return [item for item in text.split("\0") if item]


def symlinks_in(raw: str) -> list[str]:
    """The paths a `git diff -z --raw --no-renames` leaves as symlinks: each record is the modes,
    object ids and status, then the path."""
    items = nul_separated(raw)
    if len(items) % 2:
        raise ValueError(f"unexpected `git diff --raw` output: {len(items)} fields")
    found = []
    for index in range(0, len(items), 2):
        modes = items[index].split()
        if len(modes) < 2 or not modes[0].startswith(":"):
            raise ValueError(f"unexpected `git diff --raw` record: {items[index]!r}")
        if modes[1] == SYMLINK_MODE:
            found.append(items[index + 1])
    return found


def check_head(sha: str, head: str) -> None:
    """The merge commit must be the one on this push's head: GitHub remakes it after each push, so
    one fetched too soon is the previous head's, and its plan would be posted for this one."""
    second = git("rev-parse", "--verify", f"{sha}^2").strip()
    if second != head:
        raise ValueError(
            f"merge commit {sha[:12]} is on {second[:12]}, not this push's head {head[:12]}:"
            " GitHub hasn't remade it yet"
        )


def read_change(base: str, sha: str) -> tuple[list[str], list[str]]:
    """The merge commit's changed paths and the ones it leaves as symlinks, read as git objects."""
    diff = ("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "-z")
    paths = nul_separated(git(*diff, "--name-only", base, sha))
    symlinks = symlinks_in(git(*diff, "--raw", base, sha))
    return paths, symlinks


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
            f" pull request from this repository that changes only data files under `tofu/`."
            f" Planning {sha[:12]} with no approval.\n"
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
        if not event.draft:
            check_head(sha, event.head_sha)
        paths, symlinks = read_change(f"{sha}^1", sha)
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else error
        print(
            f"::error::couldn't route the plan: {detail!r}. It waits for the owner's approval.",
            file=sys.stderr,
        )
        return 1
    result = route(event, paths, symlinks)
    with args.summary.open("a", encoding="utf-8") as out:
        out.write(summary(result, sha))
    print(f"plan={'true' if result.plan else 'false'}")
    print(f"environment={result.environment}")
    print(f"sha={sha}")
    print(f"reasons={'; '.join(result.reasons)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
