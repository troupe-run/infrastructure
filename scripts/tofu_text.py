"""Values read from the OpenTofu configuration's text, for the scripts and tests that need them
without running tofu (which would need the encrypted state).

Each reader fails, naming what it expected, when the text no longer has the shape it reads, so a
refactor of the .tf file breaks loudly rather than reading nothing.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GUARD_DELIVERY_TF = REPO / "tofu" / "guard_delivery.tf"
REPOSITORIES_TF = REPO / "tofu" / "repositories.tf"

# What the repository module accepts as main_ruleset, and its default (tofu/modules/repository/
# variables.tf; a test holds these to it).
DEFAULT_RULESET = "pull-request"
RULESETS = (DEFAULT_RULESET, "app-only", "none")


class ShapeError(Exception):
    """The configuration's text isn't the shape a reader expects."""


def _file_list(text: str, name: str) -> list[str]:
    found = re.search(rf"\b{name} = toset\(\[(.*?)\]\)", text, re.S)
    if found is None:
        raise ShapeError(f"{name} isn't toset([...]) in tofu/guard_delivery.tf")
    files = re.findall(r'"([^"]+)"', found.group(1))
    if not files:
        raise ShapeError(f"{name} lists no file in tofu/guard_delivery.tf")
    return files


def guard_files(text: str) -> list[str]:
    """The `guard_files` list in guard_delivery.tf's text, in its order: what every target gets."""
    return _file_list(text, "guard_files")


def mutation_report_files(text: str) -> list[str]:
    """The `mutation_report_files` list: delivered only to the targets scripts/mutation.json
    lists (#332)."""
    return _file_list(text, "mutation_report_files")


def delivered_files(text: str) -> list[str]:
    """Every file guard_delivery.tf delivers to any repository."""
    return guard_files(text) + mutation_report_files(text)


def module_names(repositories_tf: str) -> dict[str, str]:
    """Each module "repo_*" block's key mapped to its repository's name."""
    return dict(
        re.findall(r'module "(repo_\w+)" \{.*?\n  name\s+= "([^"]+)"', repositories_tf, re.S)
    )


def _modules(repositories_tf: str) -> list[tuple[str, str, dict[str, str]]]:
    """Each module "repo_*" block's key, its repository's name, and the arguments it sets."""
    modules = []
    for key, body in re.findall(r'^module "(repo_\w+)" \{\n(.*?)^\}', repositories_tf, re.S | re.M):
        arguments = dict(re.findall(r"^  (\w+)[ \t]*=[ \t]*(.+?)[ \t]*$", body, re.M))
        name = re.fullmatch(r'"([^"]+)"', arguments.get("name", ""))
        if name is None:
            raise ShapeError(f"{key} has no quoted name in tofu/repositories.tf")
        modules.append((key, name.group(1), arguments))
    if not modules:
        raise ShapeError('no module "repo_*" in tofu/repositories.tf')
    return modules


def module_settings(repositories_tf: str) -> dict[str, dict[str, str]]:
    """Each managed repository's name mapped to the arguments its module sets, each as written: a
    string keeps its quotes, and a value over several lines is only its first."""
    return {name: arguments for _, name, arguments in _modules(repositories_tf)}


def main_rulesets(repositories_tf: str) -> dict[str, str]:
    """Each managed repository's name mapped to its module's `main_ruleset`, or the module's
    default where it sets none."""
    rulesets = {}
    for key, name, arguments in _modules(repositories_tf):
        value = arguments.get("main_ruleset", f'"{DEFAULT_RULESET}"')
        if value not in {f'"{ruleset}"' for ruleset in RULESETS}:
            raise ShapeError(
                f"{key}'s main_ruleset is {value} in tofu/repositories.tf; "
                f"use one of {', '.join(RULESETS)}, quoted"
            )
        rulesets[name] = value.strip('"')
    return rulesets


def protected_repositories(repositories_tf: str) -> set[str]:
    """The managed repositories with a ruleset on main. The lists that need a repository to exist
    on GitHub name exactly these (spec: repositories, "A repository OpenTofu creates is protected by
    a second change"; create-workspace-repo design D2)."""
    return {name for name, ruleset in main_rulesets(repositories_tf).items() if ruleset != "none"}


def pull_request_repositories(repositories_tf: str) -> set[str]:
    """The managed repositories whose main takes pull requests: not .github, whose main only the
    App changes, nor one with no ruleset yet."""
    rulesets = main_rulesets(repositories_tf)
    return {name for name, ruleset in rulesets.items() if ruleset == DEFAULT_RULESET}


def unprotected_repositories(repositories_tf: str) -> set[str]:
    """The managed repositories with no ruleset on main yet: OpenTofu may not have created them."""
    return {name for name, ruleset in main_rulesets(repositories_tf).items() if ruleset == "none"}


def guard_targets(guard_delivery_tf: str, repositories_tf: str) -> list[str]:
    """The repositories in `guard_targets`, by name, sorted."""
    found = re.search(r"guard_targets = toset\(\[(.*?)\]\)", guard_delivery_tf, re.S)
    if found is None:
        raise ShapeError("guard_targets isn't toset([...]) in tofu/guard_delivery.tf")
    names = module_names(repositories_tf)
    keys = re.findall(r"module\.(repo_\w+)\.name", found.group(1))
    if not keys:
        raise ShapeError("guard_targets names no module.repo_*.name in tofu/guard_delivery.tf")
    unknown = [key for key in keys if key not in names]
    if unknown:
        raise ShapeError(f"guard_targets names {unknown}, not in tofu/repositories.tf")
    return sorted(names[key] for key in keys)
