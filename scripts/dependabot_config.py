"""Generate each repository's .github/dependabot.yml into tofu/dependabot/, from the policy and
the declared ecosystems and labels. OpenTofu delivers the files (tofu/dependabot.tf).

Usage, after changing tofu/dependabot.json, tofu/labels/dependabot.json or the guard's delivered
workflows:
    uv run scripts/dependabot_config.py

Spec: dependency-updates; deliver-dependabot design D1 to D3. A test fails while a generated file
differs from what this writes, so the files can't drift from their sources. The policy's `ignore`
names, per repository and ecosystem, the dependencies that entry ignores (dependabot-ignore-members
design D1).
"""

import json
import sys
from pathlib import Path
from typing import Any

import yaml

import tofu_text

REPO = tofu_text.REPO
POLICY = REPO / "tofu" / "dependabot.json"
LABELS = REPO / "tofu" / "labels" / "dependabot.json"
# The one list of repositories that get coverage and mutation testing (#332).
MUTATION = REPO / "scripts" / "mutation.json"
OUT = REPO / "tofu" / "dependabot"
COMMAND = "uv run scripts/dependabot_config.py"
GENERATES = ("tofu/dependabot/*.yml",)
"""The paths this writes, as .gitattributes patterns, which scripts/generated_files.py marks
generated-by this script (spec: pr-review; review-skips-generated-copies design D4)."""

HEADER = (
    "# Generated in troupe-run/infrastructure from tofu/dependabot.json and\n"
    "# tofu/labels/dependabot.json, and delivered by its App. Change it there: an edit here is\n"
    "# drift, and the next apply reverts it.\n"
)

WORKFLOWS = ".github/workflows/"


def undirected_ecosystems(policy: dict[str, Any], labels: dict[str, Any]) -> list[str]:
    """Each repository's ecosystem that the policy gives no directory."""
    return [
        f"{repo}: ecosystem {ecosystem!r} has no directory in tofu/dependabot.json"
        for repo, ecosystems in labels["repositories"].items()
        for ecosystem in ecosystems
        if ecosystem not in policy["directories"]
    ]


def unknown_releases(policy: dict[str, Any], labels: dict[str, Any]) -> list[str]:
    """Each repository or ecosystem in the policy's releases that isn't declared for Dependabot.
    The releases say whose runtime dependencies ship, so a security update to one releases a fix
    (security-updates-release design D4); they change no generated file."""
    problems = []
    for repo, ecosystems in policy.get("releases", {}).items():
        if repo not in labels["repositories"]:
            problems.append(
                f"{repo}: in tofu/dependabot.json's releases, but not a repository in "
                "tofu/labels/dependabot.json"
            )
            continue
        problems += [
            f"{repo}: ecosystem {ecosystem!r} in tofu/dependabot.json's releases isn't one of its "
            "Dependabot ecosystems in tofu/labels/dependabot.json"
            for ecosystem in ecosystems
            if ecosystem not in labels["repositories"][repo]
        ]
    return problems


def invalid_ignores(policy: dict[str, Any], labels: dict[str, Any]) -> list[str]:
    """Each problem with the policy's ignore: a repository or ecosystem that isn't declared for
    Dependabot, an empty list, or a name listed twice (dependabot-ignore-members design D3)."""
    problems = []
    for repo, ecosystems in policy.get("ignore", {}).items():
        if repo not in labels["repositories"]:
            problems.append(
                f"{repo}: in tofu/dependabot.json's ignore, but not a repository in "
                "tofu/labels/dependabot.json"
            )
            continue
        for ecosystem, names in ecosystems.items():
            where = f"{repo}: ecosystem {ecosystem!r} in tofu/dependabot.json's ignore"
            if ecosystem not in labels["repositories"][repo]:
                problems.append(
                    f"{where} isn't one of its Dependabot ecosystems in tofu/labels/dependabot.json"
                )
            elif not names:
                problems.append(f"{where} lists no dependency; leave it out to ignore nothing")
            else:
                problems += [
                    f"{where} lists {name!r} more than once"
                    for name in sorted({n for n in names if names.count(n) > 1})
                ]
    return problems


def delivered_workflows(guard_files: list[str]) -> list[str]:
    """The workflows the guard delivers, sorted."""
    return sorted(path for path in guard_files if path.startswith(WORKFLOWS))


def entry(
    policy: dict[str, Any],
    labels: dict[str, Any],
    ecosystem: str,
    excluded: list[str],
    ignored: list[str],
) -> dict[str, Any]:
    cooldown = dict(policy["cooldown"])
    if ecosystem not in policy["semver_cooldown"]:
        cooldown = {"default-days": cooldown["default-days"]}
    update: dict[str, Any] = {
        "package-ecosystem": ecosystem,
        "directory": policy["directories"][ecosystem],
        "schedule": dict(policy["schedule"]),
        "cooldown": cooldown,
        "commit-message": dict(policy["commit-message"]),
        "labels": [labels["dependencies"]["name"], labels["ecosystems"][ecosystem]["name"]],
    }
    if ignored:
        update["ignore"] = [{"dependency-name": name} for name in ignored]
    if ecosystem == "github-actions" and excluded:
        update["exclude-paths"] = excluded
    return update


def configs(
    policy: dict[str, Any],
    labels: dict[str, Any],
    guard_files: list[str],
    guard_targets: list[str],
    report_files: list[str] | None = None,
    report_targets: list[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Each repository with ecosystems mapped to its configuration. `report_files` reach only the
    guard targets in `report_targets`: those scripts/mutation.json lists (#332)."""

    def workflows(repo: str) -> list[str]:
        if repo not in guard_targets:
            return []
        files = list(guard_files)
        if report_files and repo in (report_targets or []):
            files += report_files
        return delivered_workflows(files)

    return {
        repo: {
            "version": 2,
            "updates": [
                entry(
                    policy,
                    labels,
                    ecosystem,
                    workflows(repo),
                    policy.get("ignore", {}).get(repo, {}).get(ecosystem, []),
                )
                for ecosystem in ecosystems
            ],
        }
        for repo, ecosystems in labels["repositories"].items()
        if ecosystems
    }


class Dumper(yaml.SafeDumper):
    """Quotes every string holding a colon, so a YAML 1.1 reader can't take `00:00` for a
    base-60 number, as GitHub's examples quote `time`."""


def represent_str(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    style = '"' if ":" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


Dumper.add_representer(str, represent_str)


def render(config: dict[str, Any]) -> str:
    body = yaml.dump(config, Dumper=Dumper, sort_keys=False, default_flow_style=False, width=100)
    return HEADER + body


def generated() -> dict[str, str]:
    """Each generated file's name in tofu/dependabot/ mapped to its content."""
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    problems = (
        undirected_ecosystems(policy, labels)
        + unknown_releases(policy, labels)
        + invalid_ignores(policy, labels)
    )
    if problems:
        raise SystemExit("\n".join(problems))
    guard_delivery_tf = tofu_text.GUARD_DELIVERY_TF.read_text(encoding="utf-8")
    targets = tofu_text.guard_targets(
        guard_delivery_tf, tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")
    )
    files = tofu_text.guard_files(guard_delivery_tf)
    report = tofu_text.mutation_report_files(guard_delivery_tf)
    listed = list(json.loads(MUTATION.read_text(encoding="utf-8"))["repositories"])
    return {
        f"{repo}.yml": render(config)
        for repo, config in configs(policy, labels, files, targets, report, listed).items()
    }


def outputs(files: dict[str, str]) -> list[str]:
    """The paths, from the repository's root, of the files this writes."""
    return sorted(f"tofu/dependabot/{name}" for name in files)


def stale(out: Path, files: dict[str, str]) -> list[str]:
    """Each generated file in `out` that's missing, differs, or is no longer generated."""
    present = {path.name for path in out.glob("*.yml")} if out.is_dir() else set()
    problems = [
        f"tofu/dependabot/{name} is out of date: run `{COMMAND}`"
        for name, content in sorted(files.items())
        if name not in present or (out / name).read_text(encoding="utf-8") != content
    ]
    problems += [
        f"tofu/dependabot/{name} is no longer generated: run `{COMMAND}`"
        for name in sorted(present - files.keys())
    ]
    return problems


def write(out: Path, files: dict[str, str]) -> None:
    out.mkdir(exist_ok=True)
    for path in out.glob("*.yml"):
        if path.name not in files:
            path.unlink()
    for name, content in files.items():
        (out / name).write_text(content, encoding="utf-8")


def main() -> int:
    write(OUT, generated())
    return 0


if __name__ == "__main__":
    sys.exit(main())
