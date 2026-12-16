"""Telling a flaky leg from a real failure in a merge group the queue dropped (spec: auto-merge;
requeue-not-at-fault design D2). Split from auto_merge_requeue.py to keep each file one review's
read.

A job that ran and failed in the group is a flaky leg when the same-named job passed on the pull
request's own head, in the newest run of the same workflow there (which must have finished), and
another leg of its matrix job passed in the group: a failure that the pull request and the new main
cause together usually fails every leg. A job with no matrix (an aggregate such as `check`) counts
only when it passed on the head and, in the same run, a leg is flaky or never got a runner.
Anything that can't be read stays a real failure.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import runner_capacity
from auto_merge_github import AutoMergeError, GitHub, get_all

if TYPE_CHECKING:  # auto_merge imports auto_merge_requeue, which imports this module
    from auto_merge import PullRequest

# `<job> (<matrix values>)`, as GitHub names a matrix job's legs.
LEG = re.compile(r"^(?P<job>.+?) \((?P<values>.+)\)$")
FAILED = "failure"
PASSED = "success"
MERGE_GROUP = "merge_group"


def reader(gh: GitHub) -> runner_capacity.Gh:
    """runner_capacity's `gh api <path>` reader, answered by the evaluator's GitHub."""

    def read(args: list[str]) -> str:
        try:
            return json.dumps(gh.get(args[-1]))
        except AutoMergeError as error:
            raise runner_capacity.ReadError(str(error)) from error

    return read


@dataclass
class HeadRuns:
    """The pull request's head's runs, read once per drop, and each workflow's passed job names."""

    pr: PullRequest
    read: runner_capacity.Gh
    runs: list[Mapping[str, object]] | None = None
    passed: dict[int, set[str] | str] = field(default_factory=dict)

    def passed_jobs(self, workflow_id: int) -> set[str] | str:
        """The names of the jobs that passed in the newest run of ``workflow_id`` on the head that
        isn't a merge-queue run, if it has finished, or why they can't be known. An older finished
        run is never taken instead."""
        if workflow_id not in self.passed:
            self.passed[workflow_id] = self._read(workflow_id)
        return self.passed[workflow_id]

    def _read(self, workflow_id: int) -> set[str] | str:
        pr = self.pr
        try:
            if self.runs is None:
                path = f"repos/{pr.full}/actions/runs?head_sha={pr.head}"
                listed = get_all(pr.gh, path, "workflow_runs")
                self.runs = [item for item in listed if isinstance(item, dict)]
            mine = [
                runner_capacity.Run.from_api(item)
                for item in self.runs
                if item.get("workflow_id") == workflow_id and item.get("event") != MERGE_GROUP
            ]
            if not mine:
                return f"the head {pr.head[:7]} has no run of this workflow"
            newest = max(mine, key=lambda run: (run.number, run.attempt))
            if newest.status != "completed":
                return f"the head's run {newest.id} hasn't finished"
            jobs = runner_capacity.read_jobs(self.read, pr.full, newest.id, newest.attempt)
        except (AutoMergeError, runner_capacity.ReadError) as error:
            return f"the head's runs couldn't be read: {error}"
        return {job.name for job in jobs if job.conclusion == PASSED}


@dataclass
class Flaky:
    """One group run's jobs that `classify` left in `other`, sorted again."""

    legs: list[runner_capacity.Job] = field(default_factory=list)
    other: list[runner_capacity.Job] = field(default_factory=list)
    why: list[str] = field(default_factory=list)


def judge(
    jobs: Sequence[runner_capacity.Job],
    found: runner_capacity.Classification,
    passed_on_head: Callable[[int], set[str] | str],
    workflow_id: int,
) -> Flaky:
    """Sort ``found.other`` into flaky legs and real failures (design D2). ``jobs`` is the run's
    every job; ``passed_on_head`` gives the head's passed job names for a workflow, read only when
    a job is left to judge."""
    result = Flaky()
    if not found.other:
        return result
    passed = passed_on_head(workflow_id)
    if isinstance(passed, str):
        result.other = list(found.other)
        result.why.append(passed)
        return result
    aggregates = []
    for job in found.other:
        leg = LEG.match(job.name)
        if job.conclusion != FAILED or job.runnerless:
            result.other.append(job)
        elif job.name not in passed:
            result.other.append(job)
            result.why.append(f"`{job.name}` didn't pass on the head either")
        elif leg is None:
            aggregates.append(job)
        elif _sibling_passed(jobs, job, leg["job"]):
            result.legs.append(job)
        else:
            result.other.append(job)
            result.why.append(f"every leg of `{leg['job']}` failed")
    # An aggregate fails because of its legs: it counts only beside a leg judged not at fault.
    if result.legs or found.never_started:
        result.legs += aggregates
    else:
        result.other += aggregates
    return result


def _sibling_passed(
    jobs: Sequence[runner_capacity.Job], job: runner_capacity.Job, name: str
) -> bool:
    return any(
        other.name != job.name
        and other.conclusion == PASSED
        and (leg := LEG.match(other.name)) is not None
        and leg["job"] == name
        for other in jobs
    )
