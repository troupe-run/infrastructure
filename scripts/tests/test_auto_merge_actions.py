"""Dependabot's GitHub Actions updates on the Dependabot path (spec: auto-merge-dependabot, the
Actions requirements; merge-app-reruns-and-actions design D2-D6; #588).

The tests start from real pull requests as GitHub and git answered for them on 2026-12-17
(fixtures/auto_merge, provenance.json): infrastructure#562 (anthropics/claude-code-action 1.0.290 to
1.0.296, a patch, pinned to an annotated tag's commit), which qualifies whole once open, and
infrastructure#561 (actions/setup-node 7.1.0 to 7.2.0, a minor, in three workflows, a lightweight
tag), whose CI the owner re-ran by hand. No Dependabot Actions major has been opened in the org, so
the major and the other-change cases are #561 or #562 changed in the one answer the scenario is
about. A read the fixture doesn't hold fails the test.
"""

import base64
import json
import re

import pytest
from test_auto_merge_dependabot import CONFIG, Recorded, qualifies, refused

import auto_merge as am
import auto_merge_actions as actions
import auto_merge_dependabot as dep

pytestmark = pytest.mark.auto_merge

SETUP_NODE_OLD = "949feb2413d6458794dcd2491c4babbbce0c15c1"
SETUP_NODE_NEW = "8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce"
CLAUDE_NEW = "d305b0f28abc435c6c13fb5a49abec683fbfc74f"
REVIEW = ".github/workflows/claude-review.yml"
GUARD = ".github/workflows/guard.yml"


def opened(name: str) -> Recorded:
    """The pull request as it was before it merged: open, mergeable, not a draft."""
    recorded = Recorded(name)
    recorded.pull.update(state="OPEN", mergeable="MERGEABLE", mergeQueueEntry=None, isDraft=False)
    return recorded


def dependabot_ran_everything(recorded: Recorded) -> Recorded:
    """#561 as it would be had the owner not re-run its CI by hand."""
    for run in recorded.runs:
        if run["triggering_actor"]["login"] == "martin-at-hpsgd":
            run["triggering_actor"] = {"login": "dependabot[bot]"}
    return recorded


def edit(recorded: Recorded, path: str, old: str, new: str) -> None:
    """Change the head's copy of ``path``: ``old`` must be in it once."""
    text = recorded.file(recorded.head, path)
    assert text.count(old) == 1, (path, old)
    recorded.set_file(recorded.head, path, text.replace(old, new))


def metadata(recorded: Recorded, old: str, new: str) -> None:
    message = recorded.commits[0]["commit"]["message"]
    assert old in message, old
    recorded.commits[0]["commit"]["message"] = message.replace(old, new)


# --- A patch and a minor qualify ------------------------------------------------------------------


def test_an_actions_patch_update_pinned_to_its_annotated_tags_commit_is_queued() -> None:
    recorded = opened("infrastructure-562")
    qualifies(recorded)
    assert recorded.check("the update").saw == (
        "anthropics/claude-code-action 1.0.290 to 1.0.296 (patch, 1 pin(s)) (allowed: minor, patch)"
    )
    assert recorded.check("dependency versions only").saw.endswith(
        "; 0 lockfile(s); 1 Actions file(s) changed only in pins"
    )
    assert recorded.check("protected").saw == (
        f"none of its 1 files is protected ({REVIEW} changing only dependency versions)"
    )


def test_an_actions_minor_update_in_three_workflows_is_queued() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    qualifies(recorded)
    assert recorded.check("the update").saw == (
        "actions/setup-node 7.1.0 to 7.2.0 (minor, 3 pin(s)) (allowed: minor, patch)"
    )


def test_the_owners_re_run_of_561s_ci_is_a_re_run_by_a_person_and_is_refused() -> None:
    recorded = opened("infrastructure-561")
    ci = [r for r in recorded.runs if r["triggering_actor"]["login"] == "martin-at-hpsgd"]
    assert [(r["name"], r["run_attempt"], r["actor"]["login"]) for r in ci] == [
        ("CI", 2, "dependabot[bot]")
    ]
    refused(recorded, "started by Dependabot", "martin-at-hpsgd")


# --- Only pins change (D3) ------------------------------------------------------------------------


def test_a_line_added_to_a_workflow_is_refused() -> None:
    recorded = opened("infrastructure-562")
    pin = f"uses: anthropics/claude-code-action@{CLAUDE_NEW} # v1.0.296"
    edit(recorded, REVIEW, pin, pin + "\n        if: always()")
    refused(recorded, "dependency versions only", f"{re.escape(REVIEW)}: lines were added")


def test_another_line_changed_in_a_workflow_is_refused_naming_the_file_and_line() -> None:
    recorded = opened("infrastructure-562")
    text = recorded.file(recorded.head, REVIEW)
    lines = text.splitlines(keepends=True)
    (index,) = [i for i, line in enumerate(lines) if "claude-code-action@" in line]
    other = next(i for i in range(len(lines)) if i != index and lines[i].strip())
    lines[other] = lines[other].rstrip("\n") + "  # changed\n"
    recorded.set_file(recorded.head, REVIEW, "".join(lines))
    refused(
        recorded,
        "dependency versions only",
        rf"{re.escape(REVIEW)}: line \d+ changes more than a `uses:` pin",
    )
    assert not recorded.check("protected").ok


def test_a_pin_changed_to_another_action_is_refused() -> None:
    recorded = opened("infrastructure-562")
    edit(recorded, REVIEW, "anthropics/claude-code-action@", "anthropics/other-action@")
    refused(recorded, "dependency versions only", "changes the action")


def test_a_pin_of_an_action_dependabot_doesnt_name_is_refused() -> None:
    recorded = opened("infrastructure-562")
    for revision in (recorded.base, recorded.head):
        text = recorded.file(revision, REVIEW)
        recorded.set_file(revision, REVIEW, text.replace("anthropics/claude-code-action@",
                                                          "someone/else@"))  # fmt: skip
    refused(
        recorded, "dependency versions only", "pins someone/else, which Dependabot doesn't name"
    )


@pytest.mark.parametrize("status", ["added", "removed", "renamed"])
def test_a_workflow_that_isnt_only_modified_is_refused(status: str) -> None:
    recorded = opened("infrastructure-562")
    recorded.tape[recorded._key("GET", "/pulls/562/files")][0]["status"] = status
    refused(recorded, "dependency versions only", f"it's {status}, not modified")


def test_another_file_under_github_is_neither_a_manifest_lockfile_nor_actions_file() -> None:
    recorded = opened("infrastructure-562")
    recorded.tape[recorded._key("GET", "/pulls/562/files")][0]["filename"] = (
        ".github/dependabot.yml"
    )
    refused(
        recorded,
        "dependency versions only",
        r"\.github/dependabot\.yml is neither a manifest, a lockfile nor an Actions file",
    )


def test_with_no_actions_files_listed_a_workflow_is_refused() -> None:
    recorded = opened("infrastructure-562")
    rules = CONFIG.repositories["infrastructure"]
    pr = recorded.pr()
    off = dep.DependabotRules(**{**rules.dependabot.__dict__, "actions": ()})
    pr.rules = am.Rules(**{**rules.__dict__, "dependabot": off})
    verdict = am.judge(pr)
    assert not verdict.qualified
    assert verdict.checks[-1].name == "dependency versions only"
    assert "is neither a manifest" in verdict.checks[-1].saw


# --- The versions come from the pins (D4) ---------------------------------------------------------


def test_an_actions_major_update_is_refused_naming_the_action() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    for path in (GUARD, ".github/workflows/mutation-pr.yml", ".github/workflows/mutation.yml"):
        edit(recorded, path, f"@{SETUP_NODE_NEW} # v7.2.0", f"@{SETUP_NODE_NEW} # v8.0.0")
    metadata(recorded, "dependency-version: 7.2.0", "dependency-version: 8.0.0")
    metadata(recorded, "semver-minor", "semver-major")
    refused(recorded, "the update", r"actions/setup-node 7\.1\.0 to 8\.0\.0 is a major update")


def test_pins_that_move_differently_are_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    edit(recorded, GUARD, f"@{SETUP_NODE_NEW} # v7.2.0", f"@{SETUP_NODE_NEW} # v7.1.1")
    refused(recorded, "the update", "pins move differently: 7.1.0 to 7.1.1, 7.1.0 to 7.2.0")


def test_metadata_that_disagrees_with_the_pins_kind_is_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    metadata(recorded, "semver-minor", "semver-patch")
    refused(recorded, "the update", "7.1.0 to 7.2.0 is minor, Dependabot says patch")


def test_metadata_that_disagrees_with_the_pins_version_is_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    metadata(recorded, "dependency-version: 7.2.0", "dependency-version: 7.2.1")
    refused(recorded, "the update", "the pins say 7.2.0, Dependabot says 7.2.1")


def test_a_sha_pin_with_no_version_comment_is_refused() -> None:
    recorded = opened("infrastructure-562")
    edit(recorded, REVIEW, f"@{CLAUDE_NEW} # v1.0.296", f"@{CLAUDE_NEW}")
    refused(recorded, "dependency versions only", "has no version comment")


# --- A new SHA pin is its tag's commit (D5) -------------------------------------------------------


def tag_key(recorded: Recorded, tag: str) -> str:
    return recorded._key("GET", f"/git/ref/tags/{tag}")


def test_a_comment_that_misstates_the_pin_is_refused_naming_the_tags_commit() -> None:
    recorded = opened("infrastructure-562")
    annotated = recorded._key("GET", "anthropics/claude-code-action/git/tags/")
    recorded.tape[annotated]["object"]["sha"] = "0" * 40
    refused(
        recorded,
        "the update",
        "anthropics/claude-code-action@d305b0f is pinned as v1.0.296, but v1.0.296 names 0000000",
    )


def test_a_lightweight_tag_naming_another_commit_is_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    recorded.tape[tag_key(recorded, "v7.2.0")]["object"]["sha"] = SETUP_NODE_OLD
    refused(recorded, "the update", "is pinned as v7.2.0, but v7.2.0 names 949feb2")


def test_a_tag_that_doesnt_exist_is_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    recorded.tape[tag_key(recorded, "v7.2.0")] = {"__status__": 404}
    refused(recorded, "the update", "actions/setup-node has no tag v7.2.0")


def test_a_tag_naming_a_tree_is_refused() -> None:
    recorded = dependabot_ran_everything(opened("infrastructure-561"))
    recorded.tape[tag_key(recorded, "v7.2.0")]["object"]["type"] = "tree"
    refused(recorded, "the update", "tag v7.2.0 doesn't name a commit")


# --- Protected (D6) -------------------------------------------------------------------------------


def test_a_delivered_workflow_stays_protected_on_the_dependabot_path() -> None:
    recorded = opened("infrastructure-562")
    key = recorded._key("GET", "/contents/.github/guard-delivery.json")
    listing = json.dumps({"files": [REVIEW]}).encode()
    recorded.tape[key] = {"content": base64.b64encode(listing).decode()}
    refused(recorded, "protected", re.escape(f"changes {REVIEW}"))


def test_a_repositorys_own_protected_entry_still_protects_a_workflow() -> None:
    recorded = opened("infrastructure-562")
    rules = CONFIG.repositories["infrastructure"]
    pr = recorded.pr()
    own = (*rules.own_protected, ".github/workflows/claude-review.yml")
    pr.rules = am.Rules(**{**rules.__dict__, "own_protected": own,
                           "protected": (*rules.protected, REVIEW)})  # fmt: skip
    verdict = am.judge(pr)
    assert not verdict.qualified
    assert verdict.checks[-1].name == "protected"


def test_a_persons_pin_only_change_to_a_workflow_stays_protected() -> None:
    recorded = opened("infrastructure-562")
    recorded.pull["author"] = {"__typename": "User", "login": "someone-else"}
    pr = recorded.pr()
    (check,) = [c for c in am.judge_every(pr).checks if c.name == "protected"]
    assert not check.ok
    assert REVIEW in check.saw


# --- The pin reader on its own --------------------------------------------------------------------

BEFORE = "jobs:\n  a:\n    steps:\n      - uses: o/r@v1.2.3\n        with:\n          x: 1\n"


def moved(
    after: str, before: str = BEFORE, named: tuple[str, ...] = ("o/r",)
) -> list[actions.Move]:
    return actions.pin_moves("w.yml", before.encode(), after.encode(), named)


def test_a_tag_pin_is_read_from_its_reference() -> None:
    (move,) = moved(BEFORE.replace("@v1.2.3", "@v1.3.0"))
    assert (move.line, move.old.version, move.new.version, move.new.sha) == (
        4,
        "1.2.3",
        "1.3.0",
        None,
    )


def test_an_action_in_a_subdirectory_is_named_by_its_repository() -> None:
    before = BEFORE.replace("o/r@", "o/r/init@")
    (move,) = moved(before.replace("@v1.2.3", "@v1.3.0"), before)
    assert move.new.repository == "o/r"


@pytest.mark.parametrize(
    ("after", "said"),
    [
        (BEFORE.replace("x: 1", "x: 2"), "line 6 changes more than a `uses:` pin"),
        (BEFORE.replace("@v1.2.3", "@main"), "has no version that can be read"),
        (BEFORE.replace("@v1.2.3", "@v1.3.0 # v1.3.0"), "has a comment, but isn't a SHA pin"),
        (BEFORE.replace("@v1.2.3", f"@{'a' * 40} # v1.3.0 pinned"), "changes more than"),
        (BEFORE.replace("@v1.2.3\n", "@v1.3.0\r\n"), "changes its line ending"),
        (BEFORE.replace("      - uses", "      -  uses"), "changes more than"),
        (BEFORE + "\n", "lines were added or removed"),
    ],
)  # fmt: skip
def test_what_isnt_only_a_pin_is_unreadable(after: str, said: str) -> None:
    with pytest.raises(dep.UnreadableError, match=re.escape(said)):
        moved(after)


def test_a_file_that_isnt_text_is_unreadable() -> None:
    with pytest.raises(dep.UnreadableError, match="isn't UTF-8"):
        actions.pin_moves("w.yml", b"\xff", b"\xfe", ("o/r",))
