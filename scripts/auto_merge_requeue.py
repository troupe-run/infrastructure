"""Re-queueing a pull request the merge queue dropped for runner capacity only (spec: auto-merge;
auto-requeue-capacity design D1-D8). Split from auto_merge.py to keep each file one review's read.

The merge queue removes an entry as soon as a required check in its group fails, and a job GitHub
couldn't get a runner for fails its check as if a test had. When every run of the dropped group
that didn't pass lost jobs only to runner capacity (judged here with runner_capacity.py's one
definition, never from a comment), the same head is queued again, at most CAP times per head, and
one comment per head says what was done.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import runner_capacity
from auto_merge_git import OWNER
from auto_merge_github import AutoMergeError, GitHub, _dict, _list, _text, get_all
from auto_merge_queue import DOCS, ENQUEUE, QUEUE_ENTRY

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest

# Automatic re-queues per head: 3 tries in the queue, like a run's 3 attempts (owner, 2026-12-08).
CAP = 2
QUEUE_BOT = "github-merge-queue"
DROPPED_FOR = "failed_checks"
# How many of the pull request's queue and push events are read, newest last. A drop older than
# this window isn't found, which leaves it to the owner (the safe side).
WINDOW = 100
TIMELINE = """query($owner: String!, $name: String!, $number: Int!, $last: Int!) {
  repository(owner: $owner, name: $name) { pullRequest(number: $number) {
    timelineItems(last: $last, itemTypes: [ADDED_TO_MERGE_QUEUE_EVENT,
        REMOVED_FROM_MERGE_QUEUE_EVENT, HEAD_REF_FORCE_PUSHED_EVENT]) {
      nodes {
        __typename
        ... on AddedToMergeQueueEvent { createdAt actor { login } }
        ... on RemovedFromMergeQueueEvent { createdAt reason actor { login } beforeCommit { oid } }
        ... on HeadRefForcePushedEvent { createdAt }
      }
    }
  } }
}"""
GROUP_BRANCH = re.compile(r"^gh-readonly-queue/main/pr-(?P<number>\d+)-(?P<base>[0-9a-f]{40})$")
ROW = re.compile(r"<!-- requeue-group (?P<group>[0-9a-f]{40}) (?P<kind>[a-z-]+) -->")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", re.MULTILINE)
# Outcomes that count toward the cap; "cap" itself doesn't.
COUNTED = frozenset({"requeued", "refused", "dry-run"})
# GitHub's compare answers at most 300 files; one that size may be cut short.
COMPARE_FILES = 300
# The App whose check runs are Actions jobs, which the group's runs already judge.
ACTIONS_APP = "github-actions"


@dataclass(frozen=True)
class Drop:
    """The merge queue's last removal of the pull request, when it was for failed checks."""

    group: str
    queued_by: str
    queued_at: str
    force_pushed_since: bool


@dataclass
class Groups:
    """What the dropped group's runs show."""

    finished: bool = True
    never_started: list[str] = field(default_factory=list)
    other: list[str] = field(default_factory=list)
    runs: list[tuple[str, str]] = field(default_factory=list)  # (name, html_url)
    base: str = ""

    @property
    def capacity_only(self) -> bool:
        return self.finished and bool(self.never_started) and not self.other


def find_drop(pr: PullRequest) -> Drop | None:
    """The last merge-queue event, if it's the queue removing the entry for failed checks, with
    the queueing before it (design D2)."""
    answer = pr.gh.graphql(
        TIMELINE, {"owner": OWNER, "name": pr.repository, "number": pr.number, "last": WINDOW}
    )
    pull = _dict(_dict(answer.get("repository"), "repository").get("pullRequest"), "pullRequest")
    nodes = [
        _dict(node, "timeline item")
        for node in _list(_dict(pull.get("timelineItems"), "timelineItems").get("nodes"), "nodes")
    ]
    queue = [n for n in nodes if n.get("__typename") != "HeadRefForcePushedEvent"]
    if len(queue) < 2 or queue[-1].get("__typename") != "RemovedFromMergeQueueEvent":
        return None
    removed, added = queue[-1], queue[-2]
    if added.get("__typename") != "AddedToMergeQueueEvent":
        return None
    if _login(removed) != QUEUE_BOT or removed.get("reason") != DROPPED_FOR:
        return None
    before = removed.get("beforeCommit")
    group = before.get("oid") if isinstance(before, dict) else None
    if not isinstance(group, str):
        return None
    queued_at = _text(added.get("createdAt"), "createdAt")
    pushed = any(
        n.get("__typename") == "HeadRefForcePushedEvent" and str(n.get("createdAt")) > queued_at
        for n in nodes
    )
    return Drop(group, _login(added), queued_at, pushed)


def _login(node: Mapping[str, object]) -> str:
    actor = node.get("actor")
    login = actor.get("login") if isinstance(actor, dict) else None
    return login if isinstance(login, str) else ""


def _reader(gh: GitHub) -> runner_capacity.Gh:
    """runner_capacity's `gh api <path>` reader, answered by the evaluator's GitHub (design D2)."""

    def read(args: list[str]) -> str:
        try:
            return json.dumps(gh.get(args[-1]))
        except AutoMergeError as error:
            raise runner_capacity.ReadError(str(error)) from error

    return read


def judge_group(pr: PullRequest, group: str) -> Groups:
    """Classify every run of the merge group whose head commit is ``group``."""
    found = Groups()
    runs = get_all(pr.gh, f"repos/{pr.full}/actions/runs?head_sha={group}", "workflow_runs")
    read = _reader(pr.gh)
    for item in runs:
        run = runner_capacity.Run.from_api(item)
        branch = GROUP_BRANCH.match(run.head_branch)
        if run.event != "merge_group" or branch is None or int(branch["number"]) != pr.number:
            found.other.append(f"run {run.id} isn't this pull request's merge group")
            continue
        found.base = branch["base"]
        found.runs.append((run.name, run.html_url))
        if run.status != "completed":
            found.finished = False
            continue
        conclusion = _dict(item, "run").get("conclusion")
        if conclusion in runner_capacity.PASSED:
            continue
        try:
            jobs = runner_capacity.read_jobs(read, pr.full, run.id, run.attempt)
            kinds = runner_capacity.classify(
                jobs, runner_capacity.read_annotations(read, pr.full, jobs)
            )
        except runner_capacity.ReadError as error:
            found.other.append(f"`{run.name}` couldn't be read: {error}")
            continue
        found.never_started += [f"`{job.name}`" for job in kinds.never_started]
        found.other += [f"`{job.name}` in `{run.name}`" for job in kinds.other]
        if not kinds.never_started and not kinds.other:
            found.other.append(
                f"`{run.name}` ended {_dict(item, 'run').get('conclusion')} with no failed job"
            )
    if not runs:
        found.other.append("no runs of the group were found")
    found.other += _other_checks(pr, group)
    return found


def _other_checks(pr: PullRequest, group: str) -> list[str]:
    """The group commit's checks that aren't Actions jobs (DCO, another App's, a commit status),
    which the runs don't show: any that didn't pass is another failure (#537's review)."""
    found = []
    listed = get_all(pr.gh, f"repos/{pr.full}/commits/{group}/check-runs", "check_runs")
    for item in listed:
        check = _dict(item, "check run")
        app = check.get("app")
        if isinstance(app, dict) and app.get("slug") == ACTIONS_APP:
            continue
        if check.get("status") != "completed" or check.get("conclusion") not in (
            runner_capacity.PASSED
        ):
            found.append(
                f"check `{check.get('name')}` is {check.get('conclusion') or 'unfinished'}"
            )
    status = _dict(pr.gh.get(f"repos/{pr.full}/commits/{group}/status"), "status")
    for item in _list(status.get("statuses"), "statuses"):
        entry = _dict(item, "status")
        if entry.get("state") != "success":
            found.append(f"status `{entry.get('context')}` is {entry.get('state')}")
    return found


def _commits(answer: Mapping[str, object]) -> list[tuple[object, ...]]:
    found: list[tuple[object, ...]] = []
    for item in _list(answer.get("commits"), "commits"):
        commit = _dict(_dict(item, "commit").get("commit"), "commit")
        author = _dict(commit.get("author"), "author")
        found.append((author.get("email"), author.get("date"), commit.get("message")))
    return found


def _files(answer: Mapping[str, object]) -> dict[str, tuple[object, ...]]:
    found: dict[str, tuple[object, ...]] = {}
    for item in _list(answer.get("files"), "files"):
        entry = _dict(item, "file")
        patch = entry.get("patch")
        change = HUNK.sub("@@", patch) if isinstance(patch, str) else f"sha {entry.get('sha')}"
        name = _text(entry.get("filename"), "filename")
        found[name] = (entry.get("status"), entry.get("previous_filename"), change)
    return found


def mismatch(pr: PullRequest, drop: Drop, base: str) -> str | None:
    """Why the pull request's head isn't the one that was queued, or None when it is (design D3)."""
    if drop.force_pushed_since:
        return "it was force-pushed after it was queued"
    try:
        group = _dict(pr.gh.get(f"repos/{pr.full}/compare/{base}...{drop.group}"), "compare")
        ours = _dict(pr.gh.get(f"repos/{pr.full}/compare/main...{pr.head}"), "compare")
        for answer in (group, ours):
            commits = _list(answer.get("commits"), "commits")
            if (
                answer.get("total_commits") != len(commits)
                or len(_list(answer.get("files"), "files")) >= COMPARE_FILES
            ):
                return "a compare is too large to read whole"
        if _commits(group) != _commits(ours):
            return "its commits differ from the dropped group's"
        if _files(group) != _files(ours):
            return "its changes differ from the dropped group's"
    except AutoMergeError as error:
        return f"the group and the pull request couldn't be compared: {error}"
    return None


def _blocked(pr: PullRequest) -> str | None:
    """The simple facts a queueing needs (design D6), without the safe-PR rule."""
    data = pr.data
    if data.get("state") != "OPEN" or data.get("isDraft") is not False:
        return "it's closed or a draft"
    if data.get("baseRefName") != "main":
        return "it doesn't target main"
    if "hold" in pr.labels:
        return "it has the `hold` label"
    if data.get("mergeable") != "MERGEABLE":
        return "it conflicts with main, or GitHub hasn't worked out whether it does"
    return None


# --- The record (design D5) -------------------------------------------------------------------


@dataclass
class Record:
    comment: int | None
    rows: list[str]

    def kinds(self) -> list[tuple[str, str]]:
        return [(m["group"], m["kind"]) for row in self.rows if (m := ROW.search(row))]

    def counted(self) -> int:
        return sum(1 for _, kind in self.kinds() if kind in COUNTED)

    def has(self, group: str) -> bool:
        return any(sha == group for sha, _ in self.kinds())


def read_record(pr: PullRequest) -> Record:
    ident = pr.record("requeue", pr.head)
    if ident is None:
        return Record(None, [])
    body = next((str(c.get("body") or "") for c in pr.comments if c.get("id") == ident), "")
    return Record(ident, [line for line in body.splitlines() if ROW.search(line)])


def requeued(pr: PullRequest) -> bool:
    """Whether the App re-queued this head for runner capacity, by its own record."""
    return any(kind == "requeued" for _, kind in read_record(pr).kinds())


def row(number: int, group: str, kind: str, runs: Sequence[tuple[str, str]], did: str) -> str:
    links = ", ".join(f"[{name}]({url})" for name, url in runs) or "none found"
    return f"| {number} | <!-- requeue-group {group} {kind} --> `{group[:7]}`: {links} | {did} |"


def body(pr: PullRequest, rows: Sequence[str], last: str) -> str:
    command = runner_capacity.requeue_command(pr.full, pr.number)
    after = (
        "It's back in the queue. To stop it, add the `hold` label."
        if last == "requeued"
        else f"Re-queue it by hand with `{command}`."
    )
    return (
        f"<!-- auto-merge:requeue {pr.head} -->\n"
        f"**Runner capacity: auto-merge re-queues this** at `{pr.head}`. The merge queue dropped "
        "it because jobs never got a GitHub-hosted runner, not because anything failed, so the "
        f"same head is queued again, at most {CAP} times.\n\n"
        "| Drop | Merge group and its runs | What auto-merge did |\n|---|---|---|\n"
        + "\n".join(rows)
        + f"\n\n{after} How this works: {DOCS}"
    )


def _save(pr: PullRequest, record: Record, last: str) -> int | None:
    text = {"body": body(pr, record.rows, last)}
    if record.comment is not None:
        pr.gh.write("PATCH", f"repos/{pr.full}/issues/comments/{record.comment}", text)
        return record.comment
    answer = pr.gh.write("POST", f"repos/{pr.full}/issues/{pr.number}/comments", text)
    ident = answer.get("id") if isinstance(answer, dict) else None
    return ident if isinstance(ident, int) and not isinstance(ident, bool) else None


# --- Acting (design D6, D8) -------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """``handled``: the run's line for this pull request, and nothing else is done for it.
    Otherwise ``line`` (possibly empty) says why a drop wasn't re-queued, and the pull request is
    judged as usual."""

    handled: bool
    line: str


def requeue(pr: PullRequest, mode: str) -> Outcome:
    """Re-queue a pull request the merge queue dropped for runner capacity only, as the
    repository's switch says. Raises AutoMergeError when GitHub refuses, after recording it."""
    try:
        drop = find_drop(pr)
    except AutoMergeError as error:
        # Judged by the safe-PR rule as before, which never queues a head with a re-queue record.
        return Outcome(False, f"its merge-queue timeline couldn't be read: {error}")
    if drop is None:
        return Outcome(False, "")
    record = read_record(pr)
    if record.has(drop.group):
        return Outcome(False, f"capacity drop of {drop.group[:7]} already handled")
    groups = judge_group(pr, drop.group)
    if not groups.finished:
        return Outcome(True, "dropped from the queue; its group's runs haven't all finished")
    if not groups.capacity_only:
        return Outcome(False, "")
    why = mismatch(pr, drop, groups.base) or _blocked(pr)
    if why is not None:
        return Outcome(False, f"dropped for runner capacity, but not re-queued: {why}")
    number = len(record.rows) + 1
    if record.counted() >= CAP:
        record.rows.append(
            row(
                number, drop.group, "cap", groups.runs, f"cap of {CAP} reached: the owner re-queues"
            )
        )
        _save(pr, record, "cap")
        return Outcome(True, f"dropped for runner capacity again; the cap of {CAP} is reached")
    if mode == "dry-run":
        did = f"would have re-queued ({record.counted() + 1} of {CAP}); dry-run, so nothing was"
        record.rows.append(row(number, drop.group, "dry-run", groups.runs, did))
        _save(pr, record, "dry-run")
        return Outcome(True, "dropped for runner capacity: would have re-queued (dry-run)")
    nth = f"{record.counted() + 1} of {CAP}"
    lost = ", ".join(groups.never_started)
    record.rows.append(
        row(
            number,
            drop.group,
            "requeued",
            groups.runs,
            f"re-queued ({nth}); {lost} never got a runner",
        )
    )
    record.comment = _save(pr, record, "requeued")
    try:
        pr.gh.graphql(ENQUEUE, {"id": _text(pr.data.get("id"), "id"), "head": pr.head})
    except AutoMergeError as error:
        return _refused(pr, record, drop.group, groups.runs, number, str(error))
    return Outcome(True, f"re-queued after a runner-capacity drop ({nth})")


def _refused(
    pr: PullRequest,
    record: Record,
    group: str,
    runs: Sequence[tuple[str, str]],
    number: int,
    error: str,
) -> Outcome:
    """After GitHub refused the re-queue: fine if it's in the queue all the same; otherwise the
    record says so and the run is red. The drop isn't tried again (design D5)."""
    said = " ".join(error.split())
    try:
        answer = pr.gh.graphql(
            QUEUE_ENTRY, {"owner": OWNER, "name": pr.repository, "number": pr.number}
        )
        pull = _dict(
            _dict(answer.get("repository"), "repository").get("pullRequest"), "pullRequest"
        )
    except AutoMergeError as reread:
        said += f" (and whether it's in the queue couldn't be read: {reread})"
    else:
        if pull.get("mergeQueueEntry") is not None:
            return Outcome(True, f"re-queued (GitHub answered {error}, but it's in the queue)")
    record.rows[-1] = row(number, group, "refused", runs, f"GitHub refused the re-queue: {said}")
    if record.comment is None:
        raise AutoMergeError(f"GitHub refused the re-queue: {said}; its record couldn't be written")
    _save(pr, record, "refused")
    raise AutoMergeError(
        f"GitHub refused the re-queue: {said}. The comment says so; the owner re-queues"
    )
