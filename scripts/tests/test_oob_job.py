"""tofu.yml's oob job checks what OpenTofu can't manage whenever main is planned, with a token that
only reads, and the Actions policies with a second token that holds Administration write on
infrastructure alone (spec: oob-drift; run-oob-check-daily design D1, D2; drift-policy-token design
D1, D4).

GitHub evaluates the workflow, so these tests pin what it's given: when the job runs, the
environment that gives it the App's key, the permissions its tokens and GITHUB_TOKEN get, and that
no step but oob.py's can call GitHub with either token. oob.py's side, that it sends the policy
token only the policy reads and each is a GET, is held by test_oob_actions_policies.py."""

import copy
import json
from typing import Any

import pytest
import yaml
from conftest import REPO
from test_app_token_inputs import granted, token_steps, workflows

import tofu_text

TOFU = REPO / ".github" / "workflows" / "tofu.yml"

# What oob.py reads, and so all the token may hold (design D2's table).
PERMISSIONS = {
    "permission-contents",
    "permission-issues",
    "permission-administration",
    "permission-organization-administration",
    "permission-organization-projects",
    "permission-issue-types",
}


def tofu() -> dict[str, Any]:
    loaded = yaml.safe_load(TOFU.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def condition(job: dict[str, Any]) -> str:
    return " ".join(str(job.get("if", "")).split())


def needs(job: dict[str, Any]) -> list[str]:
    value = job.get("needs", [])
    return [value] if isinstance(value, str) else list(value)


# The policy token: what reads infrastructure's Actions policies needs, and nothing more (D1).
POLICY_TOKEN = {"permission-administration": "write"}
POLICY_OUTPUT = "${{ steps.policy-token.outputs.token }}"
# The actions the job may use; every other step only runs a command (D4).
ACTIONS = ("actions/checkout@", "astral-sh/setup-uv@", "actions/create-github-app-token@")
OOB_RUN = "uv run --no-config --no-project --python 3.15 scripts/oob.py --ci"
SHA_RUN = 'echo "sha=${RUN_SHA:-$GITHUB_SHA}" >> "$GITHUB_OUTPUT"'


def app_tokens(job: dict[str, Any]) -> list[dict[str, Any]]:
    return [s for s in job.get("steps", []) if "create-github-app-token" in str(s.get("uses", ""))]


def token_step(job: dict[str, Any], step_id: str = "token") -> dict[str, Any] | None:
    steps = [s for s in app_tokens(job) if s.get("id") == step_id]
    return steps[0] if len(steps) == 1 else None


def policy_token_problems(workflow: dict[str, Any], job: dict[str, Any]) -> list[str]:
    """The policy token is infrastructure's Administration write alone, and only oob.py gets it."""
    found = []
    ids = sorted(str(s.get("id")) for s in app_tokens(job))
    if ids != ["policy-token", "token"]:
        found.append(f"oob mints App tokens {ids}, not exactly the read-only and policy tokens")
    step = token_step(job, "policy-token")
    if step is None:
        return found
    inputs = step.get("with", {})
    if inputs.get("repositories") != "infrastructure":
        found.append(f"the policy token reaches {inputs.get('repositories')!r}, not infrastructure")
    asked = granted(step)
    if asked != POLICY_TOKEN:
        found.append(f"the policy token asks for {asked}, not {POLICY_TOKEN}")
    # Any reference to the step names its id, however it's written (`steps.policy-token`,
    # `steps['policy-token']`), so the id appears twice: the step's own, and the one use.
    uses = yaml.safe_dump(workflow).count("policy-token") - 1
    oob_env = [s.get("env", {}) for s in job["steps"] if "oob.py" in str(s.get("run"))]
    given = [env.get("OOB_POLICIES_TOKEN") for env in oob_env]
    if given != [POLICY_OUTPUT] or uses != 1:
        found.append(
            f"the policy token is used {uses} time(s) in the workflow, and oob.py gets {given}: "
            "it goes to oob.py as OOB_POLICIES_TOKEN and nowhere else"
        )
    return found


def step_problems(job: dict[str, Any]) -> list[str]:
    """Each step uses an action the job needs, or runs the commit-to-check echo or oob.py, so no
    other step can call GitHub with either token (D4)."""
    found = []
    for step in job.get("steps", []):
        uses, run = step.get("uses"), step.get("run")
        if uses is not None and not str(uses).startswith(ACTIONS):
            found.append(f"oob uses {uses!r}, not one of {list(ACTIONS)}")
        if run is not None and str(run).strip() not in {OOB_RUN, SHA_RUN}:
            found.append(f"oob runs {str(run).strip()!r}, not only the commit to check and oob.py")
        if uses is None and run is None:
            found.append(f"oob has a step that neither uses an action nor runs: {step!r}")
    return found


def problems(workflow: dict[str, Any]) -> list[str]:
    jobs = workflow["jobs"]
    if "oob" not in jobs:
        return ["there is no oob job"]
    job = jobs["oob"]
    found = []
    if condition(job) != condition(jobs["plan"]):
        found.append(f"oob runs on {condition(job)!r}, not whenever main is planned")
    environment = job.get("environment", {})
    if not isinstance(environment, dict) or environment.get("name") != "plan-main":
        found.append(f"oob's environment is {environment!r}, not plan-main")
    if job.get("permissions") != {"contents": "read"}:
        found.append(f"oob's GITHUB_TOKEN permissions are {job.get('permissions')!r}")
    if needs(job):
        found.append(f"oob needs {needs(job)}, so a failure there would stop it")
    for name, other in jobs.items():
        if "oob" in needs(other):
            found.append(f"{name} needs oob, so drift outside OpenTofu would stop it")
    found += policy_token_problems(workflow, job)
    found += step_problems(job)
    step = token_step(job)
    if step is None:
        found.append("oob doesn't mint exactly one read-only App token")
        return found
    asked = granted(step)
    if set(asked) != PERMISSIONS:
        found.append(f"oob's token asks for {sorted(asked)}, not {sorted(PERMISSIONS)}")
    for key in sorted(asked):
        if asked[key] != "read":
            found.append(f"oob's token asks for {key}: {asked[key]!r}, not read")
    script = "\n".join(str(s.get("run", "")) for s in job["steps"])
    if OOB_RUN not in script:
        found.append("oob doesn't run scripts/oob.py --ci")
    tokens = [
        s.get("env", {}).get("GH_TOKEN") for s in job["steps"] if "oob.py" in str(s.get("run"))
    ]
    if tokens != [f"${{{{ steps.{step.get('id')}.outputs.token }}}}"]:
        found.append(f"oob.py reads with {tokens}, not the read-only token")
    return found


def test_the_oob_job_is_as_designed() -> None:
    assert problems(tofu()) == []


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda jobs: jobs.pop("oob"), "there is no oob job"),
        (
            lambda jobs: jobs["oob"].update({"if": "github.event_name == 'schedule'"}),
            "not whenever main is planned",
        ),
        (lambda jobs: jobs["oob"].update({"environment": "plan-pr"}), "not plan-main"),
        (
            lambda jobs: jobs["oob"].update(
                {"permissions": {"contents": "read", "issues": "write"}}
            ),
            "GITHUB_TOKEN permissions",
        ),
        (lambda jobs: jobs["oob"].update({"needs": "plan"}), "oob needs ['plan']"),
        (lambda jobs: jobs["apply"].update({"needs": ["plan", "oob"]}), "apply needs oob"),
        (
            lambda jobs: token_step(jobs["oob"])["with"].update({"permission-contents": "write"}),  # type: ignore[index]
            "permission-contents: 'write', not read",
        ),
        (
            lambda jobs: token_step(jobs["oob"])["with"].update({"permission-pages": "read"}),  # type: ignore[index]
            "oob's token asks for",
        ),
        (
            lambda jobs: token_step(jobs["oob"])["env"].pop("INPUT_PERMISSION-ISSUE-TYPES"),  # type: ignore[index]
            "oob's token asks for",
        ),
        (
            lambda jobs: token_step(jobs["oob"])["env"].update(  # type: ignore[index]
                {"INPUT_PERMISSION-ISSUE-TYPES": "write"}
            ),
            "permission-issue-types: 'write', not read",
        ),
        (
            lambda jobs: jobs["oob"]["steps"][-1].update({"run": "uv run scripts/oob.py"}),
            "doesn't run scripts/oob.py --ci",
        ),
        (
            lambda jobs: jobs["oob"]["steps"][-1]["env"].update(
                {"GH_TOKEN": "${{ github.token }}"}
            ),
            "not the read-only token",
        ),
        (
            lambda jobs: jobs["oob"]["steps"][-1]["env"].update({"GH_TOKEN": POLICY_OUTPUT}),
            "not the read-only token",
        ),
        (
            lambda jobs: jobs["oob"]["steps"][-1]["env"].pop("OOB_POLICIES_TOKEN"),
            "it goes to oob.py as OOB_POLICIES_TOKEN and nowhere else",
        ),
        (
            lambda jobs: (
                jobs["apply"]["steps"][0].setdefault("env", {}).update({"GH_TOKEN": POLICY_OUTPUT})
            ),
            "it goes to oob.py as OOB_POLICIES_TOKEN and nowhere else",
        ),
        (
            lambda jobs: jobs["oob"]["steps"].remove(token_step(jobs["oob"], "policy-token")),
            "not exactly the read-only and policy tokens",
        ),
        (
            lambda jobs: jobs["oob"]["steps"].append(
                copy.deepcopy(token_step(jobs["oob"], "policy-token"))
            ),
            "not exactly the read-only and policy tokens",
        ),
        (
            lambda jobs: (
                jobs["apply"]["steps"][0]
                .setdefault("env", {})
                .update({"GH_TOKEN": "${{ steps['policy-token'].outputs['token'] }}"})
            ),
            "it goes to oob.py as OOB_POLICIES_TOKEN and nowhere else",
        ),
        (
            lambda jobs: token_step(jobs["oob"], "policy-token")["with"].update(  # type: ignore[index]
                {"repositories": "infrastructure,troupe"}
            ),
            "the policy token reaches 'infrastructure,troupe'",
        ),
        (
            lambda jobs: token_step(jobs["oob"], "policy-token")["with"].update(  # type: ignore[index]
                {"permission-contents": "read"}
            ),
            "the policy token asks for",
        ),
        (
            lambda jobs: token_step(jobs["oob"], "policy-token")["with"].update(  # type: ignore[index]
                {"permission-administration": "read"}
            ),
            "the policy token asks for",
        ),
        (
            lambda jobs: jobs["oob"]["steps"].append(
                {
                    "run": "gh api -X DELETE repos/troupe-run/infrastructure/actions/policies/1",
                    "env": {"GH_TOKEN": POLICY_OUTPUT},
                }
            ),
            "not only the commit to check and oob.py",
        ),
        (
            lambda jobs: jobs["oob"]["steps"].append({"uses": "some/action@v1"}),
            "oob uses 'some/action@v1'",
        ),
    ],
)
def test_each_way_the_job_can_go_wrong_is_named(change: Any, named: str) -> None:  # noqa: ANN401
    workflow = copy.deepcopy(tofu())
    change(workflow["jobs"])
    assert any(named in problem for problem in problems(workflow)), problems(workflow)


@pytest.mark.milestones
@pytest.mark.oob
def test_the_token_reaches_every_repository_oob_reads() -> None:
    step = token_step(tofu()["jobs"]["oob"])
    assert step is not None
    granted = set(step["with"]["repositories"].split(","))
    code_security = json.loads((REPO / "oob" / "code-security.json").read_text())
    milestones = json.loads((REPO / "tofu" / "milestones.json").read_text())
    read = {
        ".github",
        "troupe",
        *(r["repository"] for r in code_security["repositories"]),
        *milestones["repositories"],
    }
    assert read <= granted, sorted(read - granted)


def tokens_for_several_repositories() -> dict[str, list[str]]:
    """Each App-token step of the two workflows that plan the org which names more than one
    repository, and the ones it names. The rest name one, or take theirs from the plan."""
    return {
        f"{name} ({where})": repositories
        for name in ("tofu.yml", "tofu-pr-plan.yml")
        for where, step in token_steps(workflows()[name])
        if len(repositories := str(step["with"].get("repositories", "")).split(",")) > 1
    }


@pytest.mark.tofu
def test_each_token_for_several_repositories_names_exactly_the_protected_ones() -> None:
    """GitHub refuses a token that names a repository that doesn't exist, and one with no ruleset
    on main may not yet (create-workspace-repo design D2)."""
    found = tokens_for_several_repositories()
    jobs = sorted(where.split(":")[0] for where in found)
    assert jobs == ["tofu-pr-plan.yml (plan", "tofu.yml (oob", "tofu.yml (plan"]
    text = tofu_text.REPOSITORIES_TF.read_text(encoding="utf-8")
    protected = sorted(tofu_text.protected_repositories(text))
    assert {where: sorted(named) for where, named in found.items()} == dict.fromkeys(
        found, protected
    )
