"""`claude review completed` knows GitHub's `abandoned` result: it names the jobs that never got a
runner before deciding, and says what `abandoned` means beside the job, in runner_capacity.py's
words (spec: runner-capacity; know-abandoned-legs design D3). Here, not in
test_claude_review_workflow.py, which is at its size ceiling."""

from pathlib import Path
from typing import Any

import pytest
from test_claude_review_workflow import (
    capacity_checkout,
    capacity_step,
    completed,
    review,
    run_completed,
    warnings_and_errors,
)

import runner_capacity


def capacity_steps(w: dict[str, Any]) -> list[dict[str, Any]]:
    return [capacity_checkout(w), capacity_step(w)]


@pytest.mark.parametrize("result", ["failure", "cancelled", "abandoned"])
def test_the_capacity_steps_run_when_a_needed_job_is_failed_cancelled_or_abandoned(
    result: str,
) -> None:
    for step in capacity_steps(review()):
        assert f"contains(needs.*.result, '{result}')" in step["if"]


def test_an_abandoned_review_job_fails_the_check_saying_what_abandoned_means(
    tmp_path: Path,
) -> None:
    done = run_completed(tmp_path, REVIEW="abandoned")
    assert done.returncode == 1
    errors = warnings_and_errors(done.stdout)
    assert len(errors) == 1, errors
    said = "claude review (abandoned: GitHub's result when one of them never got a runner)"
    assert said in errors[0]


def test_a_cancelled_review_job_is_named_with_its_result_alone(tmp_path: Path) -> None:
    done = run_completed(tmp_path, REVIEW="cancelled")
    assert done.returncode == 1
    assert "claude review (cancelled)." in done.stdout
    assert runner_capacity.ABANDONED not in done.stdout


def test_the_completed_steps_words_for_abandoned_are_runner_capacitys() -> None:
    """The step can't import the script (design D3), so its copy of the words is held here."""
    script = completed(review())["run"]
    assert f'abandoned = "{runner_capacity.ABANDONED}"' in script
