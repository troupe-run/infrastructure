"""Queueing a pull request that qualifies, and its record on the pull request (spec: auto-merge;
auto-merge design D5, automerge-failed-enqueue design D1 and D2). Split from auto_merge.py to keep
each file one review's read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from auto_merge_git import OWNER
from auto_merge_github import AutoMergeError, _dict, _text

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest, Verdict

RULE = "safe-PR rule v1 (#319)"
AUTO_MERGED = "auto-merged"

ENQUEUE = """mutation($id: ID!, $head: GitObjectID!) {
  enqueuePullRequest(input: {pullRequestId: $id, expectedHeadOid: $head}) { mergeQueueEntry { id } }
}"""
QUEUE_ENTRY = """query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) { pullRequest(number: $number) { mergeQueueEntry { id } } }
}"""
DEQUEUE = """mutation($id: ID!) {
  dequeuePullRequest(input: {id: $id}) { mergeQueueEntry { id } }
}"""
DOCS = (
    "https://github.com/troupe-run/infrastructure/blob/main/docs/development-workflow.md#auto-merge"
)


def comment_body(pr: PullRequest, verdict: Verdict, kind: str, error: str = "") -> str:
    """The record of what each condition saw (spec: "A queued pull request records why"), or, for
    ``failed``, that GitHub refused the queueing and what it said (automerge-failed-enqueue D1)."""
    rule = f"{RULE}, on the Dependabot path" if pr.dependabot else RULE
    if kind == "queued":
        title = f"**Queued by auto-merge** at `{pr.head}`, under the {rule}."
        after = "To stop it, add the `hold` label: the App takes it out of the queue."
    elif kind == "failed":
        said = " ".join(error.split())
        title = (
            f"**Auto-merge couldn't queue this** at `{pr.head}`, under the {rule}. "
            f"GitHub refused, saying:\n\n> {said}"
        )
        after = "Nothing was queued. The next run tries again, and updates this comment."
    else:
        title = (
            f"**Auto-merge would have queued this** at `{pr.head}`, under the {rule}. "
            "It's in dry-run here, so nothing was queued."
        )
        after = "This is a record only; queue it by hand as usual."
    rows = "\n".join(f"| {check.name} | {check.saw} |" for check in verdict.checks)
    return (
        f"<!-- auto-merge:{kind} {pr.head} -->\n{title}\n\n| Condition | What it saw |\n|---|---|\n"
        f"{rows}\n\n{after} How this works: {DOCS}"
    )


def queue(pr: PullRequest, verdict: Verdict) -> str:
    """Queue a qualifying pull request, with its record and label. Returns its summary line."""
    # The record goes first, so a head is never queued twice even if what follows fails (D5). A
    # queueing GitHub refuses corrects it (automerge-failed-enqueue D1).
    record = _record_queued(pr, verdict)
    try:
        pr.gh.graphql(ENQUEUE, {"id": _text(pr.data.get("id"), "id"), "head": pr.head})
    except AutoMergeError as error:
        line = _refused(pr, verdict, record, str(error))
    else:
        line = "queued"
    pr.gh.write("POST", f"repos/{pr.full}/issues/{pr.number}/labels", {"labels": [AUTO_MERGED]})
    return line


def _record_queued(pr: PullRequest, verdict: Verdict) -> int | None:
    """Write the head's "queued" record, reusing the App's failed record for that head if there is
    one (automerge-failed-enqueue D2). Returns the comment's id, or None if GitHub's answer didn't
    give one, so the record can't be corrected."""
    body = {"body": comment_body(pr, verdict, "queued")}
    failed = pr.record("failed", pr.head)
    if failed is not None:
        pr.gh.write("PATCH", f"repos/{pr.full}/issues/comments/{failed}", body)
        return failed
    answer = pr.gh.write("POST", f"repos/{pr.full}/issues/{pr.number}/comments", body)
    ident = answer.get("id") if isinstance(answer, dict) else None
    return ident if isinstance(ident, int) and not isinstance(ident, bool) else None


def _refused(pr: PullRequest, verdict: Verdict, record: int | None, error: str) -> str:
    """After the queueing raised: "queued" if the pull request is in the queue all the same;
    otherwise correct the record to say it failed, and raise (automerge-failed-enqueue D1). If
    that can't be done, the record stays "queued" and the head is the owner's: never twice."""
    owners = (
        f"GitHub refused the queueing: {error}. The record still says {pr.head[:7]} was queued, "
        "so re-queueing it is the owner's"
    )
    try:
        answer = pr.gh.graphql(
            QUEUE_ENTRY, {"owner": OWNER, "name": pr.repository, "number": pr.number}
        )
        pull = _dict(_dict(answer.get("repository"), "repository").get("pullRequest"),
                     "pullRequest")  # fmt: skip
    except AutoMergeError as reread:
        raise AutoMergeError(
            f"{owners} (whether it's in the queue can't be read: {reread})"
        ) from reread
    if pull.get("mergeQueueEntry") is not None:
        return f"queued (GitHub answered {error}, but it's in the queue)"
    if record is None:
        raise AutoMergeError(f"{owners} (GitHub's answer to the record gave no comment id)")
    try:
        pr.gh.write(
            "PATCH",
            f"repos/{pr.full}/issues/comments/{record}",
            {"body": comment_body(pr, verdict, "failed", error)},
        )
    except AutoMergeError as patch:
        raise AutoMergeError(f"{owners} (the record couldn't be corrected: {patch})") from patch
    raise AutoMergeError(
        f"GitHub refused the queueing: {error}. The record says so, and the next run tries again"
    )
