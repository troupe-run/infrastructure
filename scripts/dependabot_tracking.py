"""The missed-event tracking issue that dependabot-issues keeps in infrastructure (spec:
dependency-updates; dependabot-issues-on-events design D4, D5). Split from dependabot_issues.py to
keep each file one review's read (dependabot-relink).
"""

import json
import re
import sys
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from dependabot_github import APP, ORG, Gh, ReadError, comment, gh_json, write

# How soon an event run handles a pull request Dependabot changed (spec: dependency-updates). A run
# counts a pull request still missing its issue, line or due override after this as a missed event.
BOUND = timedelta(hours=1)

# The missed-event tracking issue, in infrastructure (design D5). It carries no `dependencies` label
# and no dependabot-issue marker, so it's never taken for an update's issue.
TRACKING_REPOSITORY = "infrastructure"

TRACKING_TITLE = "Dependabot events missed"

TRACKING_LABEL = "bug"

MISSED = re.compile(r"<!-- dependabot-missed: (\[.*?\]) -->")


def tracking_issues(listed: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Open issues with the tracking title that the App opened, oldest first."""
    found = [
        issue
        for issue in listed
        if issue.get("title") == TRACKING_TITLE
        and issue.get("state") == "open"
        and "pull_request" not in issue
        and (issue.get("user") or {}).get("login") == APP
        and (issue.get("user") or {}).get("type") == "Bot"
    ]
    return sorted(found, key=lambda issue: int(issue["number"]))


def last_reported(issue: Mapping[str, Any], comments: list[dict[str, Any]]) -> list[str] | None:
    """The misses in the newest of the issue's body and the App's comments that names any."""
    posted = [str(issue.get("body") or "")] + [
        str(c.get("body") or "") for c in comments if (c.get("user") or {}).get("login") == APP
    ]
    for body in reversed(posted):
        if match := MISSED.search(body):
            try:
                listed = json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
            return [str(ref) for ref in listed] if isinstance(listed, list) else None
    return None


def decide_tracking(
    missed: list[str], issue: Mapping[str, Any] | None, last: list[str] | None, may_close: bool
) -> str:
    """open, comment, close or none. Any run opens or comments, but only one that may close does:
    the daily schedule's, having read every repository (design D5). A run minutes after a miss
    finds it already fixed, so closing then would hide a cause, such as a missing key, that's still
    there."""
    if missed and issue is None:
        return "open"
    if missed:
        return "none" if last == missed else "comment"
    return "close" if issue is not None and may_close else "none"


def tracking_report(missed: list[str], run_url: str) -> str:
    lines = [
        f"A run found {len(missed)} Dependabot pull request(s) missing an issue or "
        f"closing line over {int(BOUND.total_seconds() // 3600)} hour after they last changed. "
        "The run that Dependabot's activity starts should have handled each one, so an event was "
        "missed. This run has handled them now.",
        "",
        *[f"- {ref}" for ref in missed],
        "",
        "Check the `dependabot-dispatch` runs in the pull request's repository (a missing "
        "`DISPATCH_APP_PRIVATE_KEY` fails them), and `dependabot-issues`' `workflow_run` runs "
        "here.",
        "",
        f"Run: {run_url}",
        "",
        "This issue is kept by `dependabot-issues` (#195). It's commented on when the misses "
        "change, and closed by the daily scheduled run when it finds none, so a cause that's "
        "still there keeps it open.",
        "",
        f"<!-- dependabot-missed: {json.dumps(missed)} -->",
    ]
    return "\n".join(lines)


def track(
    missed: list[str], may_close: bool, env: Mapping[str, str], gh: Gh, in_actions: bool
) -> str | None:
    """Brings the tracking issue up to date. Returns its URL while it's open, "" when there's none,
    and None when it couldn't be read or written."""
    base = f"repos/{ORG}/{TRACKING_REPOSITORY}"
    creator = APP.replace("[", "%5B").replace("]", "%5D")
    try:
        listed = gh_json(gh, f"{base}/issues?creator={creator}&state=open&per_page=100", True)
        found = tracking_issues(listed)
        issue = found[0] if found else None
        if len(found) > 1:
            others = ", ".join(f"#{i['number']}" for i in found[1:])
            print(f"dependabot-issues: {len(found)} open tracking issues; updating "
                  f"#{issue['number'] if issue else ''}, not {others}")  # fmt: skip
        last = None
        if issue is not None and missed:
            comments = gh_json(gh, f"{base}/issues/{issue['number']}/comments?per_page=100", True)
            last = last_reported(issue, comments)
    except ReadError as error:
        print(
            f"dependabot-issues: couldn't read the tracking issue: {error}. It's left as it is.",
            file=sys.stderr,
        )
        return None
    action = decide_tracking(missed, issue, last, may_close)
    url = str(issue["html_url"]) if issue is not None else ""
    if not in_actions:
        target = f" #{issue['number']}" if issue is not None else ""
        print(
            "Not in GitHub Actions: the tracking issue would be left as it is"
            if action == "none"
            else f"Not in GitHub Actions: would {action} the tracking issue{target}"
        )
        return url
    run_url = (
        f"{env.get('GITHUB_SERVER_URL')}/{env.get('GITHUB_REPOSITORY')}/actions/runs/"
        f"{env.get('GITHUB_RUN_ID')}"
    )
    try:
        if action == "open":
            made = write(
                gh,
                "POST",
                f"{base}/issues",
                {
                    "title": TRACKING_TITLE,
                    "body": tracking_report(missed, run_url),
                    "labels": [TRACKING_LABEL],
                },
            )
            url = str(made.get("html_url") or "")
        elif action == "comment" and issue is not None:
            comment(gh, base, int(issue["number"]), tracking_report(missed, run_url))
        elif action == "close" and issue is not None:
            comment(
                gh, base, int(issue["number"]), f"The daily run found no missed event: {run_url}"
            )
            write(
                gh,
                "PATCH",
                f"{base}/issues/{issue['number']}",
                {"state": "closed", "state_reason": "completed"},
            )
            url = ""
    except ReadError as error:
        print(f"dependabot-issues: couldn't {action} the tracking issue: {error}", file=sys.stderr)
        return None
    print(f"Tracking issue: {action}{f' {url}' if url else ''}")
    return url
