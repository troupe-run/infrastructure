"""Generate each governed repository's .claude/settings.json from the guard's hooks and the plugin
policy (spec: claude-plugins; plugin-settings-531 design D1 to D3).

Usage, after changing tofu/claude-plugins.json, the guard's targets, or a hook in this repository's
.claude/settings.json:
    uv run scripts/claude_settings.py

The hooks are edited by hand in this repository's .claude/settings.json. This script owns its
`extraKnownMarketplaces` and `enabledPlugins` keys: it writes them back from the policy, and writes
each guard target's whole file to tofu/claude-settings/<repository>.json, which OpenTofu delivers
(tofu/guard_delivery.tf). A test fails while any of them differs from what this writes.

The policy's `required` list names the plugins every governed repository must enable; it refuses
an entry that leaves one out, and any top-level key it doesn't know (enable-troupe-rules).
"""

import json
import sys
from pathlib import Path
from typing import Any

import tofu_text

REPO = tofu_text.REPO
SETTINGS = REPO / ".claude" / "settings.json"
POLICY = REPO / "tofu" / "claude-plugins.json"
OUT = REPO / "tofu" / "claude-settings"
COMMAND = "uv run scripts/claude_settings.py"
SOURCE = "infrastructure"
GENERATES = ("tofu/claude-settings/*.json",)
"""The paths this writes whole, as .gitattributes patterns, which scripts/generated_files.py marks
generated-by this script (spec: pr-review; review-skips-generated-copies design D4). Not
.claude/settings.json: its hooks are edited by hand."""

# The keys this script writes; every other key is the hand-edited source's.
OWNED = ("extraKnownMarketplaces", "enabledPlugins")
MARKETPLACE_KEYS = {"name", "repo", "autoUpdate"}
POLICY_KEYS = {"marketplace", "repositories", "required"}
"""The policy's top-level keys. Any other is an error, so a misspelt `required` can't read as
"nothing required" (enable-troupe-rules design D2)."""
WHERE = "tofu/claude-plugins.json"


class PolicyError(Exception):
    """The policy can't be generated from: the message names each problem."""


def problems(policy: dict[str, Any], targets: list[str]) -> list[str]:
    """Each way the policy is wrong for these guard targets, named.

    `required`, when present, lists by bare name the plugins every governed repository's entry
    must list too (enable-troupe-rules design D1); when absent, nothing is required."""
    found: list[str] = [
        f"{WHERE}: unknown policy key `{key}`" for key in sorted(set(policy) - POLICY_KEYS)
    ]
    required = required_plugins(policy, found)
    marketplace = policy.get("marketplace")
    if not isinstance(marketplace, dict):
        return [*found, f"{WHERE}: `marketplace` must be an object with `name` and `repo`"]
    for key in sorted(set(marketplace) - MARKETPLACE_KEYS):
        found.append(f"{WHERE}: unknown marketplace key `{key}`")
    for key in ("name", "repo"):
        if not isinstance(marketplace.get(key), str) or not marketplace[key]:
            found.append(f"{WHERE}: marketplace `{key}` must be a non-empty string")
    if "autoUpdate" in marketplace and not isinstance(marketplace["autoUpdate"], bool):
        found.append(f"{WHERE}: marketplace `autoUpdate` must be true or false")
    repositories = policy.get("repositories")
    if not isinstance(repositories, dict):
        return [*found, f"{WHERE}: `repositories` must be an object"]
    governed = {SOURCE, *targets}
    for name in sorted(governed - repositories.keys()):
        found.append(f"{WHERE}: {name} is governed but has no entry")
    for name in sorted(repositories.keys() - governed):
        found.append(f"{WHERE}: {name} has an entry but is neither {SOURCE} nor a guard target")
    for name, plugins in sorted(repositories.items()):
        if not isinstance(plugins, list) or not all(isinstance(p, str) and p for p in plugins):
            found.append(f"{WHERE}: {name}'s plugins must be a list of names")
            continue
        for plugin in plugins:
            if "@" in plugin:
                found.append(
                    f"{WHERE}: {name} names {plugin}; list the plugin's bare name, "
                    f"which is enabled from the {marketplace.get('name')} marketplace"
                )
        if len(set(plugins)) != len(plugins):
            found.append(f"{WHERE}: {name} lists a plugin twice")
        if name in governed:
            for plugin in required:
                if plugin not in plugins:
                    found.append(f"{WHERE}: {name} must enable {plugin}, which `required` lists")
    return found


def required_plugins(policy: dict[str, Any], found: list[str]) -> list[str]:
    """The bare names the policy requires everywhere; each problem with them goes into `found`."""
    if "required" not in policy:
        return []
    required = policy["required"]
    if not isinstance(required, list) or not all(isinstance(p, str) and p for p in required):
        found.append(f"{WHERE}: `required` must be a list of plugin names")
        return []
    for plugin in required:
        if "@" in plugin:
            found.append(f"{WHERE}: `required` names {plugin}; list the plugin's bare name")
    if len(set(required)) != len(required):
        found.append(f"{WHERE}: `required` lists a plugin twice")
    return [plugin for plugin in dict.fromkeys(required) if "@" not in plugin]


def settings_for(base: dict[str, Any], policy: dict[str, Any], repository: str) -> dict[str, Any]:
    """`base` with the policy's marketplace and the repository's plugins, right after `$schema`."""
    marketplace = policy["marketplace"]
    entry: dict[str, Any] = {"source": {"source": "github", "repo": marketplace["repo"]}}
    if "autoUpdate" in marketplace:
        entry["autoUpdate"] = marketplace["autoUpdate"]
    owned = {
        "extraKnownMarketplaces": {marketplace["name"]: entry},
        "enabledPlugins": {
            f"{plugin}@{marketplace['name']}": True for plugin in policy["repositories"][repository]
        },
    }
    rest = {key: value for key, value in base.items() if key not in OWNED}
    result: dict[str, Any] = {}
    if "$schema" in rest:
        result["$schema"] = rest.pop("$schema")
    return {**result, **owned, **rest}


def render(settings: dict[str, Any]) -> str:
    return json.dumps(settings, indent=2) + "\n"


def generate(base: dict[str, Any], policy: dict[str, Any], targets: list[str]) -> dict[str, str]:
    """Each repository's settings, by name: this one's and each guard target's."""
    found = problems(policy, targets)
    if found:
        raise PolicyError("\n".join(found))
    return {name: render(settings_for(base, policy, name)) for name in [SOURCE, *sorted(targets)]}


def targets() -> list[str]:
    return tofu_text.guard_targets(
        tofu_text.GUARD_DELIVERY_TF.read_text(encoding="utf-8"),
        tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8"),
    )


def generated() -> dict[str, str]:
    base = json.loads(SETTINGS.read_text(encoding="utf-8"))
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    return generate(base, policy, targets())


def outputs(files: dict[str, str]) -> list[str]:
    """The paths, from the repository's root, of the files this writes whole."""
    return sorted(f"tofu/claude-settings/{name}.json" for name in files if name != SOURCE)


def stale(settings: Path, out: Path, files: dict[str, str]) -> list[str]:
    """Each settings file that's missing, differs, or is no longer generated."""
    found: list[str] = []
    if settings.read_text(encoding="utf-8") != files[SOURCE]:
        found.append(f".claude/settings.json is out of date: run `{COMMAND}`")
    present = {path.stem for path in out.glob("*.json")} if out.is_dir() else set()
    copies = {name: content for name, content in files.items() if name != SOURCE}
    found += [
        f"tofu/claude-settings/{name}.json is out of date: run `{COMMAND}`"
        for name, content in sorted(copies.items())
        if name not in present or (out / f"{name}.json").read_text(encoding="utf-8") != content
    ]
    found += [
        f"tofu/claude-settings/{name}.json is no longer generated: run `{COMMAND}`"
        for name in sorted(present - copies.keys())
    ]
    return found


def write(settings: Path, out: Path, files: dict[str, str]) -> None:
    settings.write_text(files[SOURCE], encoding="utf-8")
    out.mkdir(exist_ok=True)
    for path in out.glob("*.json"):
        if path.stem not in files or path.stem == SOURCE:
            path.unlink()
    for name, content in files.items():
        if name != SOURCE:
            (out / f"{name}.json").write_text(content, encoding="utf-8")


def main() -> int:
    try:
        files = generated()
    except PolicyError as error:
        print(error, file=sys.stderr)
        return 1
    write(SETTINGS, OUT, files)
    return 0


if __name__ == "__main__":
    sys.exit(main())
