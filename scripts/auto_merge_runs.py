"""Who started a head's pull-request workflow runs, for both of the safe-PR rule's paths (spec:
auto-merge, "A re-run by the org's own automation isn't a push"; merge-app-reruns-and-actions
design D1). "Pushed by the author" and "started by Dependabot" each pass the accounts their path
allows; this reads every run the same way for both, so the two can't drift.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

Result = tuple[bool, str]


def _login(who: object) -> str:
    login = who.get("login") if isinstance(who, dict) else None
    return login if isinstance(login, str) else str(login)


def _attempt(run: Mapping[str, object]) -> int:
    """The run's attempt, or 0 when it can't be read: an unreadable attempt is never a re-run."""
    attempt = run.get("run_attempt")
    return attempt if isinstance(attempt, int) and not isinstance(attempt, bool) else 0


def starters(run: Mapping[str, object], rerunners: Sequence[str]) -> tuple[set[str], bool]:
    """The accounts that count as having started ``run``, and whether it was a re-run by one of
    ``rerunners``. A re-run (an attempt past the first) uses the run's own head and event, so when
    one of the org's re-runners triggered it, only its actor counts. A first attempt's triggering
    actor is whoever caused the event, so it always counts."""
    actor, triggering = _login(run.get("actor")), _login(run.get("triggering_actor"))
    if triggering != actor and triggering in rerunners and _attempt(run) > 1:
        return {actor}, True
    return {actor, triggering}, False


def started(
    runs: Sequence[Mapping[str, object]],
    allowed: Sequence[str],
    rerunners: Sequence[str],
    head: str,
    by: str,
) -> Result:
    """Whether every run was started by an ``allowed`` account (named ``by`` in what it saw), and
    what it saw. With no runs, who started the head can't be read, which each caller words."""
    if not runs:
        return False, f"no workflow ran for {head[:7]} from a pull request event"
    others: set[str] = set()
    reruns: set[str] = set()
    for run in runs:
        accounts, rerun = starters(run, rerunners)
        others |= {account for account in accounts if account not in allowed}
        if rerun:
            reruns.add(_login(run.get("triggering_actor")))
    if others:
        return False, (
            f"runs for {head[:7]} were started by {', '.join(sorted(others))}, not only {by}"
        )
    again = f"; re-run by {', '.join(sorted(reruns))}" if reruns else ""
    return True, f"all {len(runs)} run(s) for {head[:7]} started by {by}{again}"
