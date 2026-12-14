"""Every create-github-app-token step gives the action only the inputs it declares (spec:
app-tokens, "An App token step gives the action only the inputs it declares"; app-token-inputs
design D2, D3).

The runner warns on every run about a `with:` key the action's action.yml doesn't declare, and about
the deprecated `app-id` (#556). The action builds its token from every INPUT_PERMISSION-* variable
(lib/get-permissions-from-inputs.js), so a permission it reads but doesn't declare is passed as the
step's environment variable instead, where the runner checks nothing.

Tests run offline, so the declared inputs are copied here from the pinned action.yml. The pin check
keeps the copy honest: a bump fails here until someone reads the new action.yml."""

import copy
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import yaml
from conftest import REPO

WORKFLOWS = REPO / ".github" / "workflows"
ACTION = "actions/create-github-app-token"
# v3.4.0. DECLARED is this commit's action.yml.
PINNED = "f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc"
# The troupe-run-infrastructure App, as `gh api apps/troupe-run-infrastructure` gives it
# (design D1).
INFRASTRUCTURE_APP_CLIENT_ID = "Iv23li53vCSupVT4fpP6"
DEPRECATED = {"app-id"}
PERMISSIONS = {
    "actions",
    "administration",
    "artifact-metadata",
    "attestations",
    "checks",
    "code-quality",
    "codespaces",
    "contents",
    "custom-properties-for-organizations",
    "dependabot-secrets",
    "deployments",
    "discussions",
    "email-addresses",
    "enterprise-custom-properties-for-organizations",
    "environments",
    "followers",
    "git-ssh-keys",
    "gpg-keys",
    "interaction-limits",
    "issues",
    "members",
    "merge-queues",
    "metadata",
    "organization-administration",
    "organization-announcement-banners",
    "organization-copilot-agent-settings",
    "organization-copilot-seat-management",
    "organization-custom-org-roles",
    "organization-custom-properties",
    "organization-custom-roles",
    "organization-events",
    "organization-external-properties-for-repos",
    "organization-hooks",
    "organization-packages",
    "organization-personal-access-token-requests",
    "organization-personal-access-tokens",
    "organization-plan",
    "organization-projects",
    "organization-secrets",
    "organization-self-hosted-runners",
    "organization-user-blocking",
    "packages",
    "pages",
    "profile",
    "pull-requests",
    "repository-custom-properties",
    "repository-hooks",
    "repository-projects",
    "secret-scanning-alerts",
    "secrets",
    "security-events",
    "single-file",
    "starring",
    "statuses",
    "vulnerability-alerts",
    "workflows",
}
DECLARED = {
    "client-id",
    "app-id",
    "private-key",
    "owner",
    "repositories",
    "enterprise",
    "skip-token-revoke",
    "github-api-url",
    *(f"permission-{name}" for name in PERMISSIONS),
}
ENV_PREFIX = "INPUT_PERMISSION-"


def granted(step: dict[str, Any]) -> dict[str, str]:
    """The permissions the action builds the token from: each `permission-*` input and each
    INPUT_PERMISSION-* variable of the step, keyed as the input would be
    (`permission-issue-types`)."""
    found = {
        str(key): str(value)
        for key, value in (step.get("with") or {}).items()
        if str(key).startswith("permission-")
    }
    for key, value in (step.get("env") or {}).items():
        if str(key).startswith(ENV_PREFIX):
            found["permission-" + str(key)[len(ENV_PREFIX) :].lower()] = str(value)
    return found


def token_steps(workflow: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    for job_name, job in (workflow.get("jobs") or {}).items():
        for index, step in enumerate(job.get("steps") or []):
            if str(step.get("uses", "")).startswith(f"{ACTION}@"):
                yield f"{job_name}: {step.get('name', f'step {index + 1}')}", step


def problems(name: str, workflow: dict[str, Any]) -> list[str]:
    found = []
    for where, step in token_steps(workflow):
        sha = str(step["uses"]).split("@", 1)[1].split()[0]
        if sha != PINNED:
            found.append(
                f"{name} ({where}) pins {ACTION}@{sha}, not {PINNED}: read that commit's "
                "action.yml and update DECLARED and PINNED"
            )
        for key in sorted(map(str, step.get("with") or {})):
            if key in DEPRECATED:
                found.append(f"{name} ({where}) gives deprecated {key}: give client-id instead")
            elif key not in DECLARED:
                hint = (
                    f": pass it as the step's env {ENV_PREFIX}{key[len('permission-') :].upper()}"
                    if key.startswith("permission-")
                    else ""
                )
                found.append(
                    f"{name} ({where}) gives {key}, which the action doesn't declare{hint}"
                )
    return found


def workflows() -> dict[str, dict[str, Any]]:
    return {
        path.name: yaml.safe_load(path.read_text(encoding="utf-8"))
        for path in sorted(WORKFLOWS.glob("*.yml"))
    }


def test_every_token_step_gives_only_declared_inputs() -> None:
    found = [problem for name, w in workflows().items() for problem in problems(name, w)]
    assert found == []


def test_the_workflows_mint_app_tokens() -> None:
    """The test above isn't vacuous: it reads the steps it's meant to."""
    assert sum(len(list(token_steps(w))) for w in workflows().values()) >= 20


def test_the_infrastructure_app_is_named_by_its_client_id() -> None:
    steps = [
        step
        for w in (workflows()["tofu.yml"], workflows()["tofu-pr-plan.yml"])
        for _, step in token_steps(w)
        if step["with"].get("private-key") == "${{ secrets.TF_VAR_github_app_pem }}"
    ]
    assert len(steps) == 7
    assert {step["with"]["client-id"] for step in steps} == {INFRASTRUCTURE_APP_CLIENT_ID}


def test_a_permission_passed_as_env_counts_as_granted() -> None:
    step = {"with": {"permission-issues": "read"}, "env": {"INPUT_PERMISSION-ISSUE-TYPES": "read"}}
    assert granted(step) == {"permission-issues": "read", "permission-issue-types": "read"}


def a_token_step(workflow: dict[str, Any]) -> dict[str, Any]:
    return next(step for _, step in token_steps(workflow))


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            lambda step: step.update(uses=f"{ACTION}@{'0' * 40} # v9"),
            f"pins {ACTION}@{'0' * 40}, not {PINNED}: read that commit's action.yml",
        ),
        (
            lambda step: step["with"].update({"app-id": 5272634}),
            "gives deprecated app-id: give client-id instead",
        ),
        (
            lambda step: step["with"].update({"permission-issue-types": "read"}),
            "gives permission-issue-types, which the action doesn't declare: pass it as the "
            "step's env INPUT_PERMISSION-ISSUE-TYPES",
        ),
        (
            lambda step: step["with"].update({"skip-revoke": "true"}),
            "gives skip-revoke, which the action doesn't declare",
        ),
    ],
    ids=["another-pin", "app-id", "undeclared-permission", "undeclared-input"],
)
def test_each_wrong_input_is_named(
    change: Callable[[dict[str, Any]], object], expected: str
) -> None:
    workflow = copy.deepcopy(workflows()["tofu.yml"])
    change(a_token_step(workflow))
    found = problems("tofu.yml", workflow)
    assert len(found) == 1
    assert expected in found[0]


def test_an_env_permission_is_no_problem() -> None:
    workflow = copy.deepcopy(workflows()["auto-merge.yml"])
    a_token_step(workflow).setdefault("env", {})["INPUT_PERMISSION-ISSUE-TYPES"] = "read"
    assert problems("auto-merge.yml", workflow) == []
