"""Hypothesis tests whose examples start processes carry a measured deadline (#545).

conftest.py imports the hook below, so every test run fails a Hypothesis test that starts a
subprocess while on Hypothesis's default deadline, and names SUBPROCESS_DEADLINE as the fix
(spec: quality-gates; openspec-scope-and-test-deadlines design D3, D4). A module of its own, so a
test can load it into a throwaway pytest project without the rest of conftest.

Where CI is set, Hypothesis loads its `ci` profile, which has no deadline at all, so nothing runs on
the default one and this check passes everything. It bites on local runs, the commit guard's
included, which is where a busy machine made the force-push test fail (#545).
"""

import sys
from collections.abc import Generator
from datetime import timedelta

import pytest
from hypothesis import settings

SUBPROCESS_DEADLINE = timedelta(seconds=2)
"""The deadline for a Hypothesis example that starts processes. Such an example is bounded by
process start-up on a shared machine, not by its own work: measured on 2026-12-09, the force-push
property test's examples each run four `git` reads, a median of 38 ms at a 1-minute load of 31
and 51 ms at 68, slowest 118 ms over 400 examples; the slowest yet seen is 370 ms, at a load of
about 17 (#545). Two seconds is over five times that, and still fails an example that hangs,
retries or reaches the network. Raise it only from new measurements, saying so here."""

_running = False
_started = 0


def _count(event: str, args: tuple[object, ...]) -> None:
    """The audit hook: counts processes started while a test's call phase runs. Never raises."""
    global _started
    if _running and event == "subprocess.Popen":
        _started += 1


sys.addaudithook(_count)  # one per process; it can't be removed, so it checks _running


def _on_default_deadline(test: object) -> bool:
    """Whether the test runs on the default profile's deadline. A test without @settings has no
    settings of its own, and takes the current profile's."""
    chosen = getattr(test, "_hypothesis_internal_use_settings", None) or settings()
    return bool(chosen.deadline == settings.get_profile("default").deadline)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Generator[None, object, object]:
    global _running, _started
    test = getattr(item, "obj", None)
    if not getattr(test, "is_hypothesis_test", False):
        return (yield)
    _running, _started = True, 0
    try:
        result = yield
    finally:
        _running = False
    if _started and _on_default_deadline(test):
        pytest.fail(
            f"{item.nodeid} started {_started} subprocesses on Hypothesis's default deadline, "
            "which load alone can exceed (#545). Fix: add "
            "`@settings(deadline=SUBPROCESS_DEADLINE)`, imported from subprocess_deadline.",
            pytrace=False,
        )
    return result
