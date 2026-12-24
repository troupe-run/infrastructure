"""Re-queueing a pull request the merge queue dropped for a reason that isn't its fault (spec:
auto-merge; auto-requeue-capacity design D1-D8, requeue-not-at-fault design D1-D6,
pace-capacity-retries design D6). Split from auto_merge.py to keep each file one review's read.

The merge queue removes an entry as soon as a required check in its group fails, and a job GitHub
couldn't get a runner for fails its check as if a test had. When every job of the dropped group
that didn't pass either never got a runner (runner_capacity.py's one definition) or is a flaky leg
(auto_merge_flaky.py), judged from GitHub's API and never from a comment, the same head is queued
again, at most its cause's cap in CAPS (then, for no runner, hourly for a day: PACED), and one
comment per head says what was done and why.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import auto_merge_flaky
import runner_capacity
from auto_merge_git import OWNER
from auto_merge_github import AutoMergeError, _dict, _list, _text, get_all
from auto_merge_queue import DOCS, ENQUEUE, QUEUE_ENTRY

if TYPE_CHECKING:  # auto_merge imports this module, so its types are read for checking only
    from auto_merge import PullRequest

# Automatic re-queues per head, by cause, counted apart (owner, 2026-12-16, #584): a drop for no
# runner (GitHub reported `abandoned` included) is proven by GitHub's own annotation; a flaky leg
# is inferred, so a real failure that looks flaky costs at most 2 more queue runs.
NO_RUNNER = "no-runner"
FLAKY = "flaky"
CAPS = {NO_RUNNER: 4, FLAKY: 2}
# Past its cap, a no-runner drop is re-queued once an hour until a day after the head's first
# re-queue (owner, 2026-12-24, #655; pace-capacity-retries design D6). A flaky leg isn't paced.
PACED = frozenset({NO_RUNNER})
HOURLY = timedelta(hours=1)
CAUSE_NAMES = {NO_RUNNER: "no runner", FLAKY: "flaky leg"}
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
# A row written before causes were recorded has none, and was for no runner (design D3).
ROW = re.compile(
    r"<!-- requeue-group (?P<group>[0-9a-f]{40}) (?P<kind>[a-z-]+)(?: (?P<cause>[a-z-]+))? -->"
)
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
    flaky: list[str] = field(default_factory=list)
    other: list[str] = field(default_factory=list)
    runs: list[tuple[str, str]] = field(default_factory=list)  # (name, html_url)
    base: str = ""

    @property
    def not_at_fault(self) -> bool:
        """Every unpassed job lost its runner, followed one that did, or is a flaky leg."""
        return self.finished and bool(self.never_started or self.flaky) and not self.other

    @property
    def cause(self) -> str:
        """A group with a flaky leg counts against the smaller cap (design D1)."""
        return FLAKY if self.flaky else NO_RUNNER

    def why(self) -> str:
        """The cause, in words, for the record's row and the run's line (design D6)."""
        parts = []
        if self.flaky:
            parts.append(f"flaky: {', '.join(self.flaky)} failed here and passed on the head")
        if self.never_started:
            parts.append(f"{', '.join(self.never_started)} never got a runner")
        return "; ".join(parts)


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


def judge_group(pr: PullRequest, group: str) -> Groups:
    """Classify every run of the merge group whose head commit is ``group``."""
    found = Groups()
    runs = get_all(pr.gh, f"repos/{pr.full}/actions/runs?head_sha={group}", "workflow_runs")
    read = auto_merge_flaky.reader(pr.gh)
    head = auto_merge_flaky.HeadRuns(pr, read)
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
            notes = runner_capacity.read_annotations(read, pr.full, jobs)
        except runner_capacity.ReadError as error:
            found.other.append(f"`{run.name}` couldn't be read: {error}")
            continue
        kinds = runner_capacity.classify(jobs, notes)
        flaky = auto_merge_flaky.judge(jobs, kinds, head.passed_jobs, run.workflow_id)
        found.never_started += [f"`{job.name}`" for job in kinds.never_started]
        found.flaky += [f"`{job.name}`" for job in flaky.legs]
        found.other += [f"`{job.name}` in `{run.name}`" for job in flaky.other]
        found.other += [f"{why} (`{run.name}`)" for why in flaky.why]
        if not kinds.never_started and not kinds.other:
            found.other.append(
                f"`{run.name}` ended {_dict(item, 'run').get('conclusion')} with no failed job"
            )
    if not runs:
        found.other.append("no runs of the group were found")
    found.other += _other_checks(pr, group)
    return found


def _other_checks(pr: PullRequest, group: str) -> list[str]:
    """The group commit's check runs that aren't Actions jobs (DCO, another App's), which the runs
    don't show: any that didn't pass is another failure (#537's review). Commit statuses aren't
    read: every required check is a check run bound to its App (tofu/required-checks.json), so a
    status can't drop a group, and the App's token has no statuses permission to read them."""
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
    return found


def _commits(answer: Mapping[str, object]) -> list[tuple[object, ...]]:
    found: list[tuple[object, ...]] = []
    for item in _list(answer.get("commits"), "commits"):
        commit = _dict(_dict(item, "commit").get("commit"), "commit")
        author = _dict(commit.get("author"), "author")
        found.append((author.get("email"), author.get("date"), commit.get("message")))
    return found


def _changed_lines(patch: str) -> tuple[str, ...]:
    """A patch's added and removed lines, in order: its context lines and hunk headers change when
    the base it's applied to moves, and the change doesn't (design D5)."""
    return tuple(line for line in patch.splitlines() if line[:1] in ("+", "-"))


def _files(answer: Mapping[str, object]) -> dict[str, tuple[object, ...]]:
    found: dict[str, tuple[object, ...]] = {}
    for item in _list(answer.get("files"), "files"):
        entry = _dict(item, "file")
        patch = entry.get("patch")
        change: object = (
            _changed_lines(patch) if isinstance(patch, str) else f"sha {entry.get('sha')}"
        )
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
    # The comment's creation, at the head's first re-queue, and its last update, at its latest
    # row. None when GitHub gave none, which reads as past the hourly re-queues (the safe side).
    created: datetime | None = None
    updated: datetime | None = None

    def kinds(self) -> list[tuple[str, str, str]]:
        """Each row's (group, kind, cause). A cause the App doesn't write is an error, never a
        row that counts toward no cap."""
        found = []
        for line in self.rows:
            if (m := ROW.search(line)) is None:
                continue
            cause = m["cause"] or NO_RUNNER
            if cause not in CAPS:
                raise AutoMergeError(
                    f"the re-queue record's row for {m['group'][:7]} names the cause {cause!r}, "
                    f"not one of {', '.join(CAPS)}"
                )
            found.append((m["group"], m["kind"], cause))
        return found

    def counted(self, cause: str) -> int:
        return sum(1 for _, kind, mine in self.kinds() if kind in COUNTED and mine == cause)

    def has(self, group: str) -> bool:
        return any(sha == group for sha, _, _ in self.kinds())


def read_record(pr: PullRequest) -> Record:
    ident = pr.record("requeue", pr.head)
    if ident is None:
        return Record(None, [])
    comment = next((c for c in pr.comments if c.get("id") == ident), {})
    body = str(comment.get("body") or "")
    return Record(
        ident,
        [line for line in body.splitlines() if ROW.search(line)],
        runner_capacity.timestamp(comment.get("created_at")),
        runner_capacity.timestamp(comment.get("updated_at")),
    )


def pace(record: Record, cause: str, now: datetime) -> tuple[str, datetime | None]:
    """For a drop past its cause's cap: "cap" (the owner's), "wait" until a time, or "due" with
    the end of the hourly re-queues (design D6)."""
    if cause not in PACED or record.created is None:
        return "cap", None
    until = record.created + runner_capacity.HOURLY_FOR
    if now >= until:
        return "cap", None
    previous = record.updated or record.created
    if now - previous < HOURLY:
        return "wait", previous + HOURLY
    return "due", until


def requeued(pr: PullRequest) -> bool:
    """Whether the App's latest act on this head was a re-queue, by its own record: an entry the
    owner put back past the cap isn't the App's."""
    kinds = read_record(pr).kinds()
    return bool(kinds) and kinds[-1][1] == "requeued"


def row(
    number: int,
    group: str,
    kind: str,
    runs: Sequence[tuple[str, str]],
    did: str,
    cause: str = NO_RUNNER,
) -> str:
    links = ", ".join(f"[{name}]({url})" for name, url in runs) or "none found"
    marker = f"<!-- requeue-group {group} {kind} {cause} -->"
    return f"| {number} | {marker} `{group[:7]}`: {links} | {did} |"


def body(pr: PullRequest, rows: Sequence[str], last: str) -> str:
    command = runner_capacity.requeue_command(pr.full, pr.number)
    after = (
        "It's back in the queue. To stop it, add the `hold` label."
        if last == "requeued"
        else f"Re-queue it by hand with `{command}`."
    )
    return (
        f"<!-- auto-merge:requeue {pr.head} -->\n"
        f"**Not this pull request's fault: auto-merge re-queues this** at `{pr.head}`. The merge "
        "queue dropped it for a reason that isn't the change's, so the same head is queued again:\n"
        f"- **no runner**: jobs never got a GitHub-hosted runner (GitHub may call the legs "
        f"`abandoned`), at once up to {CAPS[NO_RUNNER]} times, then once an hour until a day "
        "after the first;\n"
        "- **flaky leg**: a matrix leg failed here, passed on this head in its own run, and "
        f"another leg of its job passed here, at most {CAPS[FLAKY]} times.\n\n"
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


def requeue(pr: PullRequest, mode: str, now: datetime | None = None) -> Outcome:
    """Re-queue a pull request the merge queue dropped for a reason that isn't its fault, as the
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
        return Outcome(False, f"drop of {drop.group[:7]} already handled")
    groups = judge_group(pr, drop.group)
    if not groups.finished:
        return Outcome(True, "dropped from the queue; its group's runs haven't all finished")
    if not groups.not_at_fault:
        failed = "; ".join(groups.other)
        return Outcome(False, f"dropped for failed checks, not re-queued: {failed}")
    why = mismatch(pr, drop, groups.base) or _blocked(pr)
    if why is not None:
        return Outcome(False, f"dropped for a reason not its own, but not re-queued: {why}")
    cause, cap = groups.cause, CAPS[groups.cause]
    name = CAUSE_NAMES[cause]
    number = len(record.rows) + 1
    done = record.counted(cause)
    step, at = pace(record, cause, now or datetime.now(UTC)) if done >= cap else ("", None)
    if step == "wait" and at is not None:
        # No row: the drop stays unhandled, so a later run judges it again (design D6).
        return Outcome(
            True,
            f"dropped again ({groups.why()}); past the {name} cap of {cap}, it's re-queued "
            f"hourly: after {runner_capacity.when(at)}",
        )
    if step == "cap":
        did = f"{name} cap of {cap} reached: the owner re-queues ({groups.why()})"
        record.rows.append(row(number, drop.group, "cap", groups.runs, did, cause))
        _save(pr, record, "cap")
        return Outcome(True, f"dropped again ({groups.why()}); the {name} cap of {cap} is reached")
    nth = f"{done + 1} of {cap}" if at is None else f"hourly, until {runner_capacity.when(at)}"
    if mode == "dry-run":
        did = f"would have re-queued ({nth}; {groups.why()}); dry-run, so nothing was"
        record.rows.append(row(number, drop.group, "dry-run", groups.runs, did, cause))
        _save(pr, record, "dry-run")
        return Outcome(True, f"dropped ({groups.why()}): would have re-queued (dry-run)")
    did = f"re-queued ({nth}); {groups.why()}"
    record.rows.append(row(number, drop.group, "requeued", groups.runs, did, cause))
    record.comment = _save(pr, record, "requeued")
    try:
        pr.gh.graphql(ENQUEUE, {"id": _text(pr.data.get("id"), "id"), "head": pr.head})
    except AutoMergeError as error:
        return _refused(pr, record, drop.group, groups.runs, number, str(error), cause)
    return Outcome(True, f"re-queued ({nth}, {name}): {groups.why()}")


def _refused(
    pr: PullRequest,
    record: Record,
    group: str,
    runs: Sequence[tuple[str, str]],
    number: int,
    error: str,
    cause: str,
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
    record.rows[-1] = row(
        number, group, "refused", runs, f"GitHub refused the re-queue: {said}", cause
    )
    if record.comment is None:
        raise AutoMergeError(f"GitHub refused the re-queue: {said}; its record couldn't be written")
    _save(pr, record, "refused")
    raise AutoMergeError(
        f"GitHub refused the re-queue: {said}. The comment says so; the owner re-queues"
    )
