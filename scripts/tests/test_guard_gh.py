"""The gh allow-list: owner-only acts and unlisted gh commands are refused in a Claude Code session
(spec: development-workflow; refuse-admin-merge design D1-D5)."""

import io
import json
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import SCRIPTS, Repo, clean_env
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

import guard
import guard_claude

GH_RULES = ("owner-only", "gh-allow-list")


def refusal(command: str, cwd: Path | None = None) -> guard.Decision | None:
    """The first refusal the gh rules give a command, or None if they allow it. Other rules, such
    as pr-closes-issue, are left to their own tests."""
    decisions = guard.shell_decisions(command, cwd or Path.cwd())
    return next((d for d in decisions if d.rule in GH_RULES), None)


def rule(command: str, cwd: Path | None = None) -> str | None:
    found = refusal(command, cwd)
    return found.rule if found else None


# Reads (D3)


@pytest.mark.parametrize(
    "command",
    [
        "gh pr view 17 -R troupe-run/infrastructure --json state",
        "gh pr list --state merged -L 1",
        "gh pr checks 17 --watch",
        "gh pr diff 17",
        "gh pr status",
        "gh issue view 1 --comments",
        "gh issue list --state all",
        "gh issue status",
        "gh run list --workflow tofu.yml",
        "gh run view 123 --log",
        "gh run watch 123",
        "gh run download 123 -n state-after-apply",
        "gh repo view troupe-run/troupe",
        "gh repo list troupe-run --limit 100",
        "gh repo clone troupe-run/troupe",
        "gh label list",
        "gh project view 1 --owner troupe-run",
        "gh project list --owner troupe-run",
        "gh project item-list 1 --owner troupe-run",
        "gh project field-list 1 --owner troupe-run",
        "gh search issues capability",
        "gh search code foo",
        "gh workflow list",
        "gh workflow view tofu.yml",
        "gh release list",
        "gh release view v1",
        "gh secret list --env apply",
        "gh variable list",
        "gh ruleset list",
        "gh ruleset view 1",
        "gh ruleset check main",
        "gh auth status",
        "gh --version",
        "gh help pr",
        "gh",
    ],
)
def test_each_listed_read_is_allowed(command: str) -> None:
    assert rule(command) is None


def test_a_flag_before_the_command_group_is_stepped_over_but_not_its_value() -> None:
    # gh_decision steps over leading flags only, so a leading flag's value is read as the group,
    # and an unknown group is refused. This pins that behaviour through the split-guard-modules
    # refactor (design D6); the refusal is the safe side.
    assert rule("gh -R troupe-run/troupe pr list") == "gh-allow-list"


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/troupe-run/troupe/rulesets",
        "gh api repos/troupe-run/infrastructure/environments --jq '.[]'",
        "gh api -X GET repos/troupe-run/troupe/pulls/31/merge",
        "gh api -X GET search/issues -f q=capability",
        "gh api --method HEAD repos/troupe-run/troupe",
        "gh api repos/troupe-run/infrastructure/actions/runs/1/pending_deployments",
        "gh api orgs/troupe-run/installations",
        'gh api graphql -f query=\'{ organization(login:"troupe-run") { projectV2(number:1) '
        "{ title } } }'",
        "gh api graphql -f query='query Q { viewer { login } }'",
    ],
)
def test_a_gh_api_read_is_allowed_on_any_endpoint(command: str) -> None:
    assert rule(command) is None


# Waiting for a pull request's events (allow-event-listen design D1, D3; #477): gh event listen is a
# read, whatever its flags. It creates or reuses an account-level subscription that expires on its
# own, and the owner's decision covers that. Managing subscriptions directly isn't allowed.

EVENT_LISTEN = (
    "gh event listen --resource https://github.com/troupe-run/troupe/pull/42 "
    "--event com.github.pull_request.state.changed.v1"
)


@pytest.mark.parametrize(
    "command",
    [
        EVENT_LISTEN,
        f"{EVENT_LISTEN} --timeout 30m",
        f"{EVENT_LISTEN} --follow",
        f"{EVENT_LISTEN} --count 2 --jq .data.conclusion",
        "gh event listen --subscription 1234 --timeout 10m",
    ],
)
def test_listening_for_a_pull_request_s_events_is_allowed(command: str) -> None:
    assert rule(command) is None


@pytest.mark.parametrize(
    "command",
    [
        "gh event subscription create --resource https://github.com/troupe-run/troupe/pull/42 "
        "--event x",
        "gh event subscription delete 1234",
        "gh event subscription list",
        "gh event subscription view 1234",
    ],
)
def test_managing_event_subscriptions_is_refused(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert found.problem == "gh event subscription isn't on the guard's gh allow-list."


def test_a_graphql_query_whose_strings_mention_mutation_is_a_read() -> None:
    command = "gh api graphql -f query='{ search(query:\"mutation { mergePullRequest }\") { x } }'"
    assert rule(command) is None


# Workflow writes (D3)


@pytest.mark.parametrize(
    "command",
    [
        "gh pr create --title t --body 'Closes #16'",
        "gh pr edit 17 --title t",
        "gh pr ready 17",
        "gh pr close 17",
        "gh pr reopen 17",
        "gh pr comment 17 --body hi",
        "gh pr checkout 17",
        "gh issue create --title t --body b",
        "gh issue comment 14 --body hi",
        "gh issue edit 1 --body-file b.md",
        "gh issue close 14",
        "gh issue reopen 14",
        "gh project item-add 1 --owner troupe-run --url https://github.com/x/y/issues/1",
        "gh project item-edit --id x --field-id y --project-id z --text t",
        "gh project item-archive 1 --owner troupe-run --id x",
        "gh workflow run tofu.yml --ref main",
        "gh run rerun 123",
        "gh run cancel 123",
    ],
)
def test_each_listed_workflow_write_is_allowed(command: str) -> None:
    assert rule(command) is None


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/troupe-run/infrastructure/issues/14/comments -f body=hi",
        "gh api -X POST repos/troupe-run/troupe/issues/3/labels -f 'labels[]=bug'",
        "gh api -X DELETE repos/troupe-run/troupe/issues/3/labels/bug",
        "gh api repos/troupe-run/troupe/issues/3/sub_issues -F sub_issue_id=9",
        "gh api -X DELETE repos/troupe-run/troupe/issues/3/sub_issue -F sub_issue_id=9",
        "gh api -X PATCH repos/troupe-run/troupe/issues/3 -f state=closed",
        "gh api repos/troupe-run/troupe/pulls/3/comments -f body=hi",
        "gh api repos/troupe-run/troupe/pulls/3/reviews -f event=COMMENT",
    ],
)
def test_each_listed_api_write_is_allowed(command: str) -> None:
    assert rule(command) is None


# No GraphQL mutation is allowed: each everyday write has one way to do it, its gh command
# (guard-issue-mutations design D1).


@pytest.mark.parametrize(
    "mutation",
    [
        "updateIssue",
        "addSubIssue",
        "removeSubIssue",
        "addComment",
        "addProjectV2ItemById",
        "updateProjectV2ItemFieldValue",
        "updateIssueIssueType",
        "addBlockedBy",
        "removeBlockedBy",
    ],
)
def test_an_everyday_write_sent_as_a_graphql_mutation_is_refused(mutation: str) -> None:
    command = f"gh api graphql -f query='mutation {{ {mutation}(input:{{id:\"x\"}}) {{ a }} }}'"
    assert rule(command) == "gh-allow-list"


@pytest.mark.parametrize(
    "command",
    [
        "gh issue edit 29 --type Feature",
        "gh issue edit 29 --remove-type",
        "gh issue edit 29 --add-blocked-by 63",
        "gh issue edit 29 --remove-blocked-by 63",
        "gh issue edit 29 --add-sub-issue 64",
    ],
)
def test_the_same_write_through_gh_issue_edit_is_allowed(command: str) -> None:
    assert rule(command) is None


# A refused mutation is named, with the gh command that does the same (guard-issue-mutations
# design D2, D3).

D1_EQUIVALENTS = {
    "updateIssue": "gh issue edit <n>",
    "updateIssueIssueType": "gh issue edit <n> --type <name>",
    "addBlockedBy": "gh issue edit <n> --add-blocked-by <m>",
    "removeBlockedBy": "gh issue edit <n> --remove-blocked-by <m>",
    "addSubIssue": "gh issue edit <n> --add-sub-issue <m>",
    "removeSubIssue": "gh issue edit <n> --remove-sub-issue <m>",
    "addComment": "gh issue comment <n>",
    "addProjectV2ItemById": "gh project item-add <number> --owner <org> --url <url>",
    "updateProjectV2ItemFieldValue": (
        "gh project item-edit --id <item> --field-id <field> --project-id <project>"
    ),
}
SAMPLES = {
    "<n>": "29", "<m>": "63", "<number>": "2", "<name>": "Feature", "<login>": "octocat",
    "<org>": "troupe-run", "<url>": "https://github.com/troupe-run/troupe/issues/1",
    "<item>": "PVTI_1", "<field>": "PVTF_1", "<project>": "PVT_1", "<value>": "x",
    "<title>": "t", "<file>": "body.md", "<owner>": "troupe-run", "<repo>": "troupe",
    "<comment id>": "3012345678", "<text>": "Fixed.",
    "<issue URL>": "https://github.com/troupe-run/troupe/issues/656",
}  # fmt: skip


def graphql(*mutations: str) -> str:
    fields = " ".join(f'{name}(input:{{id:"x"}}) {{ a }}' for name in mutations)
    return f"gh api graphql -f query='mutation {{ {fields} }}'"


@pytest.mark.parametrize(("mutation", "command"), sorted(D1_EQUIVALENTS.items()))
def test_a_refused_everyday_mutation_is_named_and_its_fix_names_the_gh_command(
    mutation: str, command: str
) -> None:
    found = refusal(graphql(mutation))
    assert found is not None
    assert found.problem == f"GraphQL mutation {mutation} isn't on the guard's gh allow-list."
    assert f"For {mutation}, run {command}" in found.fix


def test_a_refused_label_mutation_s_fix_names_gh_issue_edit_add_label() -> None:
    found = refusal(graphql("addLabelsToLabelable"))
    assert found is not None
    assert "gh issue edit <n> --add-label <name>" in found.fix


# A fix that names a way doesn't also invite an addition to the list: that's what sent a session to
# the owner for a second way to reply (guard-names-thread-reply-route design D3).


def test_a_refused_mutation_with_a_way_doesn_t_invite_adding_it_to_the_list() -> None:
    found = refusal(graphql("addLabelsToLabelable"))
    assert found is not None
    assert "add it to the list" not in found.fix
    assert "Ask the owner" not in found.fix


def test_mutations_with_and_without_a_way_ask_the_owner_only_for_those_without() -> None:
    found = refusal(graphql("addComment", "deleteIssue"))
    assert found is not None
    assert "For addComment, run gh issue comment <n>" in found.fix
    assert found.fix.endswith(
        "For deleteIssue, ask the owner, or add it to the list in troupe-run/infrastructure "
        "(scripts/guard_gh.py)."
    )
    assert "addComment, ask" not in found.fix


@pytest.mark.parametrize("mutation", ["deleteIssue", "addPullRequestReview"])
def test_a_mutation_with_no_allowed_gh_command_is_named_and_no_command_is_offered(
    mutation: str,
) -> None:
    found = refusal(graphql(mutation))
    assert found is not None
    assert found.problem == f"GraphQL mutation {mutation} isn't on the guard's gh allow-list."
    assert " run gh " not in found.fix
    assert "Ask the owner" in found.fix


def test_several_mutations_are_each_named_once_in_query_order() -> None:
    found = refusal(graphql("addComment", "addBlockedBy", "addComment"))
    assert found is not None
    assert found.problem == (
        "GraphQL mutations addComment, addBlockedBy aren't on the guard's gh allow-list."
    )
    assert found.fix.index("For addComment") < found.fix.index("For addBlockedBy")
    assert found.fix.count("For addComment") == 1


def test_a_graphql_refusal_s_fix_leaves_out_the_rest_read_note() -> None:
    found = refusal(graphql("addComment"))
    assert found is not None
    assert "-X GET" not in found.fix


def test_a_rest_refusal_s_message_is_unchanged() -> None:
    found = refusal("gh api -X POST repos/troupe-run/troupe/git/refs -f ref=refs/heads/x")
    assert found is not None
    assert found.problem == (
        "gh api POST repos/troupe-run/troupe/git/refs isn't on the guard's gh allow-list."
    )
    assert found.fix == guard.NOT_LISTED_FIX


# A blocked-by link across repositories has one way, gh issue edit with the blocker's issue URL
# (xrepo-blocked-by design D1, D2)


@pytest.mark.parametrize(
    ("mutation", "flag"),
    [("addBlockedBy", "--add-blocked-by"), ("removeBlockedBy", "--remove-blocked-by")],
)
def test_a_blocked_by_mutation_s_fix_names_the_url_form_for_another_repository(
    mutation: str, flag: str
) -> None:
    found = refusal(graphql(mutation))
    assert found is not None
    assert f"gh issue edit <n> -R <owner>/<repo> {flag} <issue URL>" in found.fix


@pytest.mark.parametrize(
    ("command", "fix"),
    [
        (
            "gh api -X POST repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by "
            "-F issue_id=4321",
            "gh issue edit 501 -R troupe-run/infrastructure --add-blocked-by <issue URL>",
        ),
        (
            "gh api -X DELETE "
            "repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by/4321",
            "gh issue edit 501 -R troupe-run/infrastructure --remove-blocked-by <issue URL>",
        ),
    ],
)
def test_a_rest_blocked_by_write_is_refused_and_its_fix_names_gh_issue_edit(
    command: str, fix: str
) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert fix in found.fix
    assert "add it to the list" not in found.fix
    assert "Ask the owner" not in found.fix


@pytest.mark.parametrize(
    "command",
    [
        "gh issue edit 501 -R troupe-run/infrastructure "
        "--add-blocked-by https://github.com/troupe-run/troupe/issues/656",
        "gh issue edit 501 -R troupe-run/infrastructure "
        "--remove-blocked-by https://github.com/troupe-run/troupe/issues/656",
        "gh api repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by",
        "gh api repos/troupe-run/troupe/issues/656 --jq .id",
    ],
)
def test_a_blocked_by_link_across_repositories_and_its_reads_are_allowed(command: str) -> None:
    assert rule(command) is None


def filled(command: str) -> str:
    for placeholder, sample in SAMPLES.items():
        command = command.replace(placeholder, sample)
    assert "<" not in command, f"no sample for a placeholder in {command!r}"
    return command


def test_every_gh_command_the_hints_name_is_allowed() -> None:
    commands = [c for cs in guard.GH_MUTATION_EQUIVALENTS.values() for c in cs]
    commands += [template for _, _, template in guard.GH_API_EQUIVALENTS]
    assert commands
    assert [c for c in commands if rule(filled(c)) is not None] == []


def test_every_hinted_mutation_is_refused_as_unlisted() -> None:
    hinted = set(guard.GH_MUTATION_EQUIVALENTS)
    assert hinted >= set(D1_EQUIVALENTS)
    assert hinted & guard.GH_MUTATIONS_ALLOWED == set()
    assert hinted & set(guard.GH_MUTATIONS_OWNER_ONLY) == set()


# owner-only (D3), with each message group (D5)


@pytest.mark.parametrize(
    ("command", "group"),
    [
        ("gh pr merge 17 --rebase --admin", "merge"),
        ("gh pr merge 17 --admin=true", "merge"),
        # A plain merge too: on a blocked pull request it turns on auto-merge, which lands it later
        # with no look from the owner (review-findings-by-severity design D5a).
        ("gh pr merge 17 --rebase", "merge"),
        ("gh pr merge 17 --rebase --admin=false", "merge"),
        ("gh pr merge 17 --auto", "merge"),
        ("gh pr merge", "merge"),
        ("gh pr merge 17 -R troupe-run/troupe --rebase", "merge"),
        (
            "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: "
            '{pullRequestId: "PR_1"}) { clientMutationId } }\'',
            "merge",
        ),
        (
            "gh api graphql -f query='mutation { enqueuePullRequest(input: "
            '{pullRequestId: "PR_1"}) { clientMutationId } }\'',
            "merge",
        ),
        ("gh api -X PUT repos/troupe-run/troupe/pulls/31/merge", "merge"),
        ("gh api repos/troupe-run/troupe/pulls/31/merge -f merge_method=rebase", "merge"),
        ("gh api -X PUT https://api.github.com/repos/troupe-run/troupe/pulls/31/merge", "merge"),
        ("gh api -XPUT /repos/{owner}/{repo}/pulls/31/merge", "merge"),
        ("gh api -X PUT repos/$OWNER/$REPO/pulls/$PR/merge", "merge"),
        (
            "gh api repos/troupe-run/infrastructure/actions/runs/1/pending_deployments "
            "-F 'environment_ids[]=1' -f state=approved -f comment=ok",
            "deployment",
        ),
        ("gh api -X POST repos/troupe-run/troupe/rulesets --input r.json", "gates"),
        ("gh api -X PUT repos/troupe-run/troupe/rulesets/24895454 --input r.json", "gates"),
        ("gh api -X DELETE repos/troupe-run/troupe/rulesets/24895454", "gates"),
        ("gh api -X DELETE orgs/troupe-run/rulesets/1", "gates"),
        ("gh api -X PUT repos/troupe-run/troupe/branches/main/protection --input p.json", "gates"),
        ("gh api -X DELETE repos/troupe-run/troupe/branches/main/protection", "gates"),
        ("gh api -X PUT repos/troupe-run/infrastructure/environments/apply", "gates"),
        (
            "gh api -X POST repos/troupe-run/infrastructure/environments/apply/"
            "deployment-branch-policies -f name=x",
            "gates",
        ),
        ("gh secret set TF_VAR_x --env apply", "admin"),
        ("gh secret delete TF_VAR_x", "admin"),
        ("gh variable set X --body y", "admin"),
        ("gh variable delete X", "admin"),
        ("gh repo create troupe-run/new-thing --public", "admin"),
        ("gh repo create spike-x --public", "admin"),
        ("gh repo edit troupe-run/troupe --enable-wiki", "admin"),
        ("gh repo rename website -R troupe-run/troupe.run", "admin"),
        ("gh repo archive troupe-run/troupe --yes", "admin"),
        ("gh repo unarchive troupe-run/troupe --yes", "admin"),
        ("gh repo delete troupe-run/troupe --yes", "admin"),
        ("gh repo transfer x/y troupe-run", "admin"),
        ("gh issue transfer 1 troupe-run/troupe", "admin"),
        ("gh issue delete 1 --yes", "admin"),
        ("gh label create cap:x --color 000000", "admin"),
        ("gh label edit bug --color 000000", "admin"),
        ("gh label delete bug --yes", "admin"),
        ("gh label clone troupe-run/troupe", "admin"),
        ("gh project create --owner troupe-run --title x", "admin"),
        ("gh project delete 2 --owner troupe-run", "admin"),
        ("gh project edit 1 --owner troupe-run --title y", "admin"),
        ("gh project close 1 --owner troupe-run", "admin"),
        ("gh project copy 1 --source-owner troupe-run --target-owner x --title y", "admin"),
        ("gh project link 1 --owner troupe-run --repo troupe", "admin"),
        ("gh project unlink 1 --owner troupe-run --repo troupe", "admin"),
        ("gh project mark-template 1 --owner troupe-run", "admin"),
        ("gh project field-create 1 --owner troupe-run --name x --data-type TEXT", "admin"),
        ("gh project field-delete --id x", "admin"),
        ("gh api -X PATCH repos/troupe-run/infrastructure -F has_projects=true", "admin"),
        ("gh api -X DELETE repos/troupe-run/troupe", "admin"),
        ("gh api -X PUT repos/troupe-run/website/pages -f build_type=workflow", "admin"),
        ("gh api -X POST repos/troupe-run/troupe/labels -f name=x", "admin"),
        ("gh api -X PUT repos/troupe-run/troupe/collaborators/someone", "admin"),
        ("gh api -X PUT repos/troupe-run/troupe/private-vulnerability-reporting", "admin"),
        ("gh api -X POST repos/troupe-run/troupe/hooks -f name=web", "admin"),
        ("gh api -X PATCH orgs/troupe-run -f blog=x", "admin"),
        ("gh api -X POST orgs/troupe-run/issue-types -f name=Bug", "admin"),
        ("gh api -X PUT orgs/troupe-run/members/someone", "admin"),
        ("gh api -X POST orgs/troupe-run/teams -f name=x", "admin"),
        ("gh api -X PUT repos/troupe-run/troupe/actions/secrets/X -f encrypted_value=y", "admin"),
        ("gh api -X POST repos/troupe-run/troupe/actions/variables -f name=X", "admin"),
        ("gh auth token", "credentials"),
        ("gh auth login", "credentials"),
        ("gh auth logout", "credentials"),
        ("gh auth refresh -s admin:org", "credentials"),
        ("gh auth switch", "credentials"),
        ("gh auth setup-git", "credentials"),
        ("gh auth status --show-token", "credentials"),
        ("gh auth status -t", "credentials"),
    ],
)
def test_each_owner_only_act_is_refused_with_its_message(command: str, group: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "owner-only"
    problem, fix = guard.OWNER_ONLY_MESSAGES[group]
    # A name built by the shell ($OWNER/$REPO) adds why it isn't a throwaway one after these.
    assert found.problem.startswith(problem)
    assert found.fix.startswith(fix)


@pytest.mark.parametrize(
    ("mutation", "group"),
    [
        ("mergePullRequest", "merge"),
        ("approveDeployments", "deployment"),
        ("rejectDeployments", "deployment"),
        ("createRepositoryRuleset", "gates"),
        ("updateRepositoryRuleset", "gates"),
        ("deleteRepositoryRuleset", "gates"),
        ("createBranchProtectionRule", "gates"),
        ("updateBranchProtectionRule", "gates"),
        ("deleteBranchProtectionRule", "gates"),
        ("updateProjectV2Field", "admin"),
    ],
)
def test_each_owner_only_graphql_mutation_is_refused(mutation: str, group: str) -> None:
    command = (
        f"gh api graphql -f query='mutation M($id: ID!) {{ {mutation}(input:{{a:1}}) {{ b }} }}'"
    )
    found = refusal(command)
    assert found is not None
    assert found.rule == "owner-only"
    assert found.problem == guard.OWNER_ONLY_MESSAGES[group][0]


def test_an_aliased_owner_only_mutation_is_still_refused() -> None:
    command = "gh api graphql -f query='mutation { ok: mergePullRequest(input:{a:1}) { b } }'"
    assert rule(command) == "owner-only"


def test_a_mutation_read_from_a_query_file_is_checked(tmp_path: Path) -> None:
    (tmp_path / "q.graphql").write_text(
        'mutation {\n  mergePullRequest(input: {pullRequestId: "x"}) { clientMutationId }\n}\n',
        encoding="utf-8",
    )
    assert rule("gh api graphql -F query=@q.graphql", tmp_path) == "owner-only"


def test_a_mutation_read_from_an_input_file_is_checked(tmp_path: Path) -> None:
    body = {"query": "mutation { approveDeployments(input: {}) { deployments { id } } }"}
    (tmp_path / "body.json").write_text(json.dumps(body), encoding="utf-8")
    assert rule("gh api graphql --input body.json", tmp_path) == "owner-only"


def test_owner_only_applies_in_any_organisation() -> None:
    assert rule("gh pr merge 1 -R someone-else/thing --admin") == "owner-only"
    assert rule("gh api -X DELETE repos/someone-else/thing/rulesets/1") == "owner-only"


# gh-allow-list (D1, D3)


@pytest.mark.parametrize(
    "command",
    [
        "gh co 17",
        "gh my-extension do-something",
        "gh extension install owner/gh-thing",
        "gh alias set m 'pr merge --admin'",
        "gh config set editor vim",
        "gh gist create notes.md",
        "gh ssh-key add key.pub",
        "gh release create v1",
        "gh pr lock 17",
        "gh api -X PUT repos/troupe-run/troupe/contents/x.txt -f message=m -f content=eA==",
        "gh api -X POST repos/troupe-run/troupe/git/refs -f ref=refs/heads/x -f sha=abc",
        "gh api -X POST repos/troupe-run/troupe/statuses/abc -f state=success -f context=check",
        "gh api user/repos -f name=x",
    ],
)
def test_an_unlisted_gh_command_is_refused(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert "isn't on the guard's gh allow-list" in found.problem
    assert "-X GET" in found.fix


@pytest.mark.parametrize(
    "command",
    [
        "gh api graphql -F query=@-",
        "gh api graphql --input -",
        "gh api graphql -F query=@missing.graphql",
        "gh api graphql --input missing.json",
        "gh api graphql -f query='mutation { updateIssue(input:{a:1}) { b }'",
        "gh api graphql",
    ],
)
def test_a_graphql_query_that_can_t_be_read_first_is_refused_with_the_fix(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert "can't be checked" in found.problem
    assert "earlier command" in found.fix


def test_a_mutation_after_a_read_in_the_same_document_is_refused() -> None:
    command = (
        "gh api graphql -f query='query { viewer { login } } "
        "mutation { addComment(input:{a:1}) { c } }'"
    )
    assert rule(command) == "gh-allow-list"


def test_owner_only_is_checked_before_the_allow_list() -> None:
    command = (
        "gh api graphql -f query='mutation { createCommitOnBranch(input:{a:1}) { c } "
        "mergePullRequest(input:{a:1}) { b } }'"
    )
    assert rule(command) == "owner-only"


# Throwaway repositories (D2)


@pytest.mark.parametrize("name", ["infra-probe-20261013", "spike-x", "bakeoff-specs-y"])
@pytest.mark.parametrize(
    "template",
    [
        "gh repo create troupe-run/{name} --public",
        "gh api -X PUT repos/troupe-run/{name}/contents/x.txt -f message=m -f content=eA==",
        "gh api -X POST repos/troupe-run/{name}/rulesets --input r.json",
        "gh api -X POST repos/troupe-run/{name}/statuses/abc -f state=success",
        "gh pr merge 1 -R troupe-run/{name} --rebase --admin",
        "gh label create x -R troupe-run/{name}",
        "gh release create v1 -R troupe-run/{name}",
        "GH_REPO=troupe-run/{name} gh secret set X",
    ],
)
def test_anything_may_be_done_to_a_throwaway_repository(template: str, name: str) -> None:
    assert rule(template.format(name=name)) is None


@pytest.mark.parametrize(
    "command",
    [
        "gh repo delete troupe-run/infra-probe-20261013 --yes",
        "gh api -X DELETE repos/troupe-run/infra-probe-20261013",
        "gh repo archive troupe-run/infra-probe-20261013 --yes",
    ],
)
def test_a_probe_repository_may_be_deleted(command: str) -> None:
    assert rule(command) is None


@pytest.mark.parametrize("name", ["spike-claude-docker", "bakeoff-specs"])
@pytest.mark.parametrize(
    "template",
    [
        "gh repo delete troupe-run/{name} --yes",
        "gh repo archive troupe-run/{name} --yes",
        "gh repo unarchive troupe-run/{name} --yes",
        "gh repo rename x -R troupe-run/{name}",
        "gh api -X DELETE repos/troupe-run/{name}",
        "gh api -X PATCH repos/troupe-run/{name} -F archived=false",
    ],
)
def test_a_spike_or_bake_off_record_can_t_be_deleted_or_unarchived(
    template: str, name: str
) -> None:
    assert rule(template.format(name=name)) == "owner-only"


@pytest.mark.parametrize(
    "command",
    [
        "gh repo delete someone-else/infra-probe-x --yes",
        "gh repo create infra-probe-x --public",
        "gh api -X POST repos/someone-else/spike-x/rulesets --input r.json",
        "gh repo delete troupe-run/troupe-infra-probe --yes",
    ],
)
def test_the_prefixes_count_only_in_troupe_run(command: str) -> None:
    assert rule(command) == "owner-only"


def test_an_extension_isn_t_exempt_on_a_throwaway_repository() -> None:
    assert rule("gh my-extension go -R troupe-run/infra-probe-x") == "gh-allow-list"


def test_credentials_aren_t_exempt_on_a_throwaway_repository() -> None:
    assert rule("GH_REPO=troupe-run/infra-probe-x gh auth token") == "owner-only"


# A throwaway repository is judged by the name the command writes (probe-repositories D1, D4)

SHELL_BUILT_NAMES = [
    ("gh repo create troupe-run/$P --public", "owner-only"),
    ('gh repo create "troupe-run/$P" --public', "owner-only"),
    ("gh repo create troupe-run/${P} --public", "owner-only"),
    ("gh repo create troupe-run/$(echo infra-probe-x) --public", "owner-only"),
    ("gh repo create troupe-run/`echo infra-probe-x` --public", "owner-only"),
    ("gh repo create troupe-run/infra-probe-$N --public", "owner-only"),
    ("gh secret set X -R troupe-run/$P --body y", "owner-only"),
    ("GH_REPO=troupe-run/$P gh secret set X --body y", "owner-only"),
    ("gh api -X POST repos/troupe-run/$P/git/refs -f ref=refs/heads/x -f sha=abc", "gh-allow-list"),
]


@pytest.mark.parametrize(("command", "expected"), SHELL_BUILT_NAMES)
def test_a_name_built_by_the_shell_is_judged_as_a_live_repository(
    command: str, expected: str
) -> None:
    assert rule(command) == expected


def test_a_read_of_a_name_built_by_the_shell_is_still_allowed() -> None:
    assert rule("gh repo view troupe-run/$P") is None


ISSUE_216_COMMAND = (
    'gh repo edit --help | grep -i "pull\\|sponsor" ; P=infra-probe-20261028-prs; '
    'gh repo create troupe-run/$P --public --add-readme --description "x"'
)


def test_216_s_chained_command_is_refused_only_for_its_repo_create() -> None:
    refused = [d for d in guard.shell_decisions(ISSUE_216_COMMAND, Path.cwd()) if d.refused]
    assert [d.rule for d in refused] == ["owner-only"]
    assert rule('gh repo edit --help | grep -i "pull\\|sponsor"') is None
    assert (
        rule("gh repo edit --help ; gh repo create troupe-run/infra-probe-20261028-prs --public")
        is None
    )


@pytest.mark.parametrize(
    "command",
    [
        "gh api -X POST repos/troupe-run/infra-probe-x/git/refs -f ref=refs/heads/x -f sha=abc",
        "gh api -X PATCH repos/troupe-run/infra-probe-x -F has_pull_requests=false",
        "gh api -X PUT repos/troupe-run/infra-probe-x/contents/a.txt -f message=m -f content=YQ==",
        "gh pr create -R troupe-run/infra-probe-x --title t --body x",
    ],
)
def test_a_probe_named_out_takes_217_s_writes(command: str) -> None:
    assert [d for d in guard.shell_decisions(command, Path.cwd()) if d.refused] == []


def test_a_graphql_mutation_isn_t_exempt_on_a_probe() -> None:
    query = (
        'mutation { updateRepository(input: {repositoryId: "R_probe", hasIssuesEnabled: false}) '
        "{ clientMutationId } }"
    )
    found = refusal(f"gh api graphql -f query={shlex.quote(query)}")
    assert found is not None
    assert found.rule == "gh-allow-list"
    assert "updateRepository" in found.problem


@pytest.mark.parametrize(("command", "expected"), SHELL_BUILT_NAMES)
def test_a_name_built_by_the_shell_says_why_it_isn_t_a_throwaway_repository(
    command: str, expected: str
) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == expected
    base = guard._owner_only("admin") if expected == "owner-only" else None
    if base is not None:
        assert found.problem.startswith(base.problem)
    assert found.fix.startswith(base.fix if base else guard.NOT_LISTED_FIX)
    named = re.search(r"named by the shell \((troupe-run/[^)]*\)?)\)", found.problem)
    assert named is not None
    assert named.group(1) in command
    assert "judges it as a live one" in found.problem
    assert found.fix.endswith("write its name out.")


@pytest.mark.parametrize(
    "command",
    ["gh repo create $R --public", "gh api -X PUT repos/$OWNER/$REPO/pulls/1/merge"],
)
def test_a_name_whose_owner_is_built_by_the_shell_says_why_too(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert "named by the shell" in found.problem


def test_another_owner_s_name_built_by_the_shell_gets_the_plain_refusal() -> None:
    assert refusal("gh repo create someone-else/$P --public") == guard._owner_only("admin")


def test_a_live_repository_s_refusal_is_unchanged() -> None:
    assert refusal("gh repo create troupe-run/my-repo --public") == guard._owner_only("admin")
    assert refusal("gh api -X POST repos/troupe-run/troupe/git/refs -f ref=x") == guard._not_listed(
        "gh api POST repos/troupe-run/troupe/git/refs"
    )


# Mentions and chains


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'refuse gh pr merge --admin and gh auth token'",
        "git commit -q -F - <<'EOF'\nfix: refuse gh pr merge --admin\n\ngh auth token too\nEOF",
        "echo 'gh api graphql mergePullRequest'",
        "grep -n 'gh secret set' README.md",
    ],
)
def test_a_mention_isn_t_a_command(command: str) -> None:
    assert rule(command) is None


def test_a_refused_act_chained_after_an_allowed_one_is_refused() -> None:
    assert rule("gh pr view 1 && gh pr merge 1 --admin") == "owner-only"
    assert rule("gh run list; gh auth token | pbcopy") == "owner-only"


# The survey (D4): one example of each command shape agents ran in earlier sessions, written here
# rather than read from transcripts, classified as design D4's table says.

SURVEY: list[tuple[str, str | None]] = [
    ("gh run list -R troupe-run/infrastructure --workflow tofu.yml --branch main", None),
    ("gh run view 38221592710 -R troupe-run/infrastructure --json jobs", None),
    ("gh run watch 123", None),
    ("gh pr view 17 -R troupe-run/infrastructure --json comments", None),
    ("gh pr checks 17 -R troupe-run/infrastructure --watch --interval 10", None),
    ("gh pr list -R troupe-run/infrastructure --state merged -L 1", None),
    ("gh issue view 1 -R troupe-run/infrastructure --json body", None),
    ("gh issue list -R troupe-run/infrastructure --state all", None),
    ("gh repo view troupe-run/infra-probe-20261012", None),
    ("gh repo list troupe-run --limit 100 --json name,isArchived", None),
    ("gh api repos/troupe-run/troupe/commits/refs/pull/13/head/check-runs", None),
    ("gh api repos/troupe-run/infrastructure/rulesets", None),
    (
        'gh api graphql -f query=\'{ organization(login:"troupe-run") { projectV2(number:2) '
        "{ title } } }'",
        None,
    ),
    ("gh pr create -R troupe-run/infrastructure --title t --body-file pr.md", None),
    ("gh issue create -R troupe-run/infrastructure --title t --body-file b.md", None),
    ("gh issue comment 14 -R troupe-run/infrastructure --body-file c.md", None),
    ("gh issue edit 1 -R troupe-run/infrastructure --body-file issue1.md", None),
    ("gh pr merge 2 -R troupe-run/infra-probe-20261012 --rebase", None),
    ("gh project item-add 2 --owner troupe-run --url https://github.com/x/y/issues/4", None),
    (
        "gh api graphql -f query='mutation { updateIssue(input:{id:\"x\"}) { issue { id } } }'",
        "gh-allow-list",
    ),
    ("gh api repos/troupe-run/troupe/issues/3/sub_issues -F sub_issue_id=9", None),
    ("gh workflow run tofu.yml -R troupe-run/infrastructure --ref main", None),
    ("gh repo create troupe-run/infra-probe-20261012 --public --add-readme", None),
    ("gh repo delete troupe-run/infra-probe-20261012 --yes", None),
    (
        "gh api -X POST repos/troupe-run/infra-probe-20261012/statuses/96aa494 -f state=success",
        None,
    ),
    ("gh api -X PATCH repos/troupe-run/infra-probe-20261012 -F has_projects=true", None),
    ("gh label create cap:x -R troupe-run/troupe --color 1D76DB", "owner-only"),
    ("gh secret set TF_VAR_github_app_pem --env apply -R troupe-run/infrastructure", "owner-only"),
    ("gh repo edit troupe-run/website --homepage https://troupe.run", "owner-only"),
    ("gh api -X PUT repos/troupe-run/website/pages -f cname=troupe.run", "owner-only"),
    ("gh api -X POST orgs/troupe-run/issue-types -f name=Decision", "owner-only"),
    ("gh project create --owner troupe-run --title x", "owner-only"),
    ("gh project link 2 --owner troupe-run --repo infra-probe-20261012", "owner-only"),
    (
        "gh api graphql -f query='mutation { updateProjectV2Field(input:{a:1}) { b } }'",
        "owner-only",
    ),
    ("gh issue transfer 3 troupe-run/troupe", "owner-only"),
    ("gh api -X PUT repos/troupe-run/troupe/private-vulnerability-reporting", "owner-only"),
    ("gh auth token", "owner-only"),
    ("gh pr merge 1 -R troupe-run/infrastructure --rebase --admin", "owner-only"),
]


@pytest.mark.parametrize(("command", "expected"), SURVEY)
def test_each_surveyed_command_is_classified_as_the_design_says(
    command: str, expected: str | None
) -> None:
    assert rule(command) == expected


# End to end, through the PreToolUse hook


def run_hook(repo: Repo, command: str) -> str:
    payload: dict[str, object] = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": str(repo.path),
    }
    out = io.StringIO()
    guard.run_claude_pre_tool_use(payload, stdout=out)
    return out.getvalue()


def grant(repo: Repo, rule_id: str) -> None:
    subprocess.run(
        [sys.executable, str(SCRIPTS / "guard.py"), "override", rule_id, "--reason", "owner says"],
        cwd=repo.path,
        capture_output=True,
        text=True,
        check=True,
        env=clean_env(),
    )


def test_the_hook_denies_an_admin_merge_naming_the_rule_and_fix(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    output = json.loads(run_hook(repo, "gh pr merge 17 --rebase --admin"))
    decision = output["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "guard: owner-only:" in decision["permissionDecisionReason"]
    assert "Ask the owner to merge it" in decision["permissionDecisionReason"]


def test_the_hook_allows_a_read(make_repo: Callable[[], Repo]) -> None:
    repo = make_repo()
    assert run_hook(repo, "gh pr view 17 --json state") == ""


def test_an_owner_only_override_lets_exactly_one_command_through(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    grant(repo, "owner-only")
    assert run_hook(repo, "gh pr merge 17 --rebase --admin") == ""
    assert "owner-only" in run_hook(repo, "gh pr merge 17 --rebase --admin")


def test_an_allow_list_override_doesn_t_unlock_an_owner_only_refusal(
    make_repo: Callable[[], Repo],
) -> None:
    repo = make_repo()
    grant(repo, "gh-allow-list")
    assert "owner-only" in run_hook(repo, "gh auth token")
    assert run_hook(repo, "gh extension install owner/gh-thing") == ""


# Help requests (refuse-substituted-pr-body design D4, D5)

TABLE_KEYS = {
    *guard.GH_READS,
    *guard.GH_WORKFLOW_WRITES,
    *guard.GH_NOT_GRANTED,
    *guard.GH_OWNER_ONLY,
}
TABLE_GROUPS = sorted({group for group, _ in TABLE_KEYS})
TABLE_SUBCOMMANDS = sorted({sub for _, sub in TABLE_KEYS if sub})
HELP_FLAGS = ("--help", "-h")
TAIL_WORDS = (
    "x", "17", "--title", "--description", "--body", "-R", "troupe-run/.github", "--admin", "--web",
    *HELP_FLAGS,
)  # fmt: skip


def in_help_shape(words: list[str]) -> bool:
    """D4's shape, written out here rather than imported: gh, a group, words that aren't flags,
    then --help or -h as the last word. (The guard also needs the group to be a built-in one, so
    this is wider; the property below only uses commands outside it.)"""
    return (
        len(words) >= 3
        and words[0] == "gh"
        and words[-1] in HELP_FLAGS
        and not any(word.startswith("-") for word in words[1:-1])
    )


@st.composite
def gh_command_outside_the_help_shape(draw: st.DrawFn) -> list[str]:
    group = draw(st.sampled_from([*TABLE_GROUPS, "codespace", "myext", "co", "ext", "extension"]))
    words = ["gh", group]
    if draw(st.booleans()):
        words.append(draw(st.sampled_from([*TABLE_SUBCOMMANDS, "exec", "list"])))
    words += draw(st.lists(st.sampled_from(TAIL_WORDS), max_size=4))
    assume(not in_help_shape(words))
    return words


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(words=gh_command_outside_the_help_shape())
def test_a_command_outside_the_help_shape_is_decided_as_if_there_were_no_help_rule(
    words: list[str],
) -> None:
    command = shlex.join(words)
    with_rule = guard.shell_decisions(command, Path.cwd())
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(guard_claude, "gh_help_request", lambda words: False, raising=False)
        without_rule = guard.shell_decisions(command, Path.cwd())
    assert with_rule == without_rule


@pytest.mark.parametrize(
    "command",
    [
        "gh pr --help",
        "gh codespace -h",
        "gh repo create myrepo --help",
        "gh repo edit --help",
        "gh label create -h",
        "gh auth token --help",
        "gh copilot --help",
        "GH_REPO=x gh pr create --help",
        "gh pr create -h",
        "gh event --help",
        "gh event listen --help",
    ],
)
def test_a_request_for_a_built_in_command_s_help_goes_ahead(command: str) -> None:
    assert not any(d.refused for d in guard.shell_decisions(command, Path.cwd()))


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("gh label create x --description --help", "owner-only"),
        ("gh co --help", "gh-allow-list"),
        ("gh myext --help", "gh-allow-list"),
        ("gh extension exec myext --help", "gh-allow-list"),
        ("gh ext exec myext --help", "gh-allow-list"),
        ("gh pr create --help x", "pr-closes-issue"),
        ("gh pr create --title --help", "pr-closes-issue"),
        ("uv run scripts/guard.py override --help", "guard-tamper"),
    ],
)
def test_a_help_flag_gh_wouldn_t_treat_as_help_is_judged_as_the_command(
    command: str, expected: str
) -> None:
    refused = [d.rule for d in guard.shell_decisions(command, Path.cwd()) if d.refused]
    assert expected in refused


@pytest.mark.parametrize(
    ("command", "granted"),
    [
        ("gh pr --help", False),
        ("gh repo edit --help", False),
        ("gh codespace -h", False),
        ("gh issue view --help", True),
        ("gh pr create -h", True),
    ],
)
def test_a_help_request_is_granted_only_as_the_command_it_asks_about_would_be(
    command: str, granted: bool
) -> None:
    assert guard.grantable(command, Path.cwd(), Path.cwd()) is granted


# Lifting a hold is the owner's (spec: development-workflow, "Removing the hold label is the
# owner's"; auto-merge design D9): the label stops auto-merge, so an agent can't lift its own.


@pytest.mark.parametrize(
    "command",
    [
        "gh pr edit 41 --remove-label hold",
        "gh pr edit 41 --remove-label bug,hold",
        "gh pr edit 41 --remove-label=HOLD -R troupe-run/troupe",
        "gh pr edit 41 --add-label x --remove-label 'needs:owner, Hold'",
        "gh issue edit 41 --remove-label hold",
        "gh pr edit 41 --remove-label bug --remove-label hold",
        'gh pr edit 41 --remove-label "$L"',
        'gh pr edit 41 --remove-label "$(printf ho)ld"',
        "gh issue edit 41 --remove-label bug,`echo hold`",
    ],
)
def test_removing_the_hold_label_is_owner_only(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "owner-only"
    problem, fix = guard.OWNER_ONLY_MESSAGES["hold"]
    assert found.problem.startswith(problem)
    assert found.fix.startswith(fix)


@pytest.mark.parametrize(
    "command",
    [
        "gh pr edit 41 --add-label hold",
        "gh pr edit 41 --remove-label needs:owner",
        "gh pr edit 41 --remove-label holdout",
        "gh issue edit 41 --remove-label bug",
        "gh pr edit 41 --remove-label hold -R troupe-run/infra-probe-x",
    ],
)
def test_adding_hold_and_removing_other_labels_stay_allowed(command: str) -> None:
    assert refusal(command) is None


@pytest.mark.parametrize(
    "command",
    [
        "gh api -X DELETE repos/troupe-run/troupe/issues/41/labels/hold",
        "gh api -X DELETE repos/troupe-run/troupe/issues/41/labels/HOLD",
        "gh api -X DELETE repos/troupe-run/troupe/issues/41/labels/%68old",
        "gh api -X DELETE repos/troupe-run/troupe/issues/41/labels",
        "gh api -X PATCH repos/troupe-run/troupe/issues/41 -f 'labels[]=bug'",
        "gh api -X PATCH repos/troupe-run/troupe/issues/41 -F labels=@labels.json",
        "gh api -X PATCH repos/troupe-run/troupe/issues/41 --input missing.json",
    ],
)
def test_lifting_a_hold_through_the_api_is_owner_only(command: str) -> None:
    found = refusal(command)
    assert found is not None
    assert found.rule == "owner-only"
    assert found.problem.startswith(guard.OWNER_ONLY_MESSAGES["hold"][0])


def test_a_patch_whose_input_sets_labels_is_owner_only(tmp_path: Path) -> None:
    (tmp_path / "edit.json").write_text('{"labels": ["bug"]}', encoding="utf-8")
    command = "gh api -X PATCH repos/troupe-run/troupe/issues/41 --input edit.json"
    found = refusal(command, tmp_path)
    assert found is not None
    assert found.rule == "owner-only"


@pytest.mark.parametrize("mutation", ["removeLabelsFromLabelable", "clearLabelsFromLabelable"])
def test_lifting_a_hold_through_graphql_is_refused(mutation: str) -> None:
    query = f'mutation {{ {mutation}(input: {{labelableId: "I_1"}}) {{ clientMutationId }} }}'
    found = refusal(f"gh api graphql -f query='{query}'")
    assert found is not None


@pytest.mark.parametrize(
    "command",
    [
        "gh api -X DELETE repos/troupe-run/troupe/issues/41/labels/bug",
        "gh api -X POST repos/troupe-run/troupe/issues/41/labels -f 'labels[]=hold'",
        "gh api -X PATCH repos/troupe-run/troupe/issues/41 -f body=x",
    ],
)
def test_other_label_and_issue_writes_through_the_api_stay_allowed(command: str) -> None:
    assert refusal(command) is None
