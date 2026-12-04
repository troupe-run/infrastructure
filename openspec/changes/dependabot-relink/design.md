# Design

## Context

`scripts/dependabot_issues.py`'s `plan()` gives each open Dependabot pull request an issue. It looks first for an App
issue whose hidden marker names the pull request (`{"dependency", "directory", "ecosystem", "pull"}`), then for an
open issue for the same dependency whose pull request is gone (a relink), and otherwise opens one. An issue that names
the pull request but is closed is reopened when it was closed as not planned. When it was closed as completed it is
left alone, and the pull request gets nothing: "a change took the update over", and Dependabot will close its pull
request as up to date.

What the run read for website#168 on 2026-12-03 (fixtures `pull-website-168.json` and `issue-website-172.json` in `scripts/tests/fixtures/dependabot-issues/`, from the API):
#168 open, title `chore(deps): Bump @astrojs/starlight from 0.43.1 to 0.43.2`, branch
`dependabot/npm_and_yarn/astrojs/starlight-0.43.1` (Dependabot kept the branch name), and a description with no
`Closes` line. #172 is closed as completed at 13:39:35Z, titled `Update @astrojs/starlight from 0.42.11 to 0.43.1`,
with marker `{"dependency": "@astrojs/starlight", "directory": "/", "ecosystem": "npm_and_yarn", "pull": 168}`.
Nothing in the marker says which versions the issue was for. Only its title does.

## Goals / Non-Goals

**Goals:**
- A pull request Dependabot reused for a newer update after a change completed its issue gets a new issue and its
  closing line, on the next run (proposal; #471).
- A pull request still proposing the update a change completed is left as today.

**Non-Goals:**
- Telling a reuse from the pull request's events or timeline. The run reads only the API's metadata and the
  description (dependabot-issues design D6), and an event read would need another permission.
- Reopening or retitling the completed issue (D1).
- Backfilling versions into existing markers. Old markers are read through the title fallback (D2) until their issues
  age out of the 30-day closed lookback.

## Decisions

### D1. A new issue, never a reopen (owner, 2026-12-04)

A reused pull request gets a new issue (Task, `dependencies`, the board, the release in progress only for a security
update), exactly as `open` makes one. Its description gets `Closes #<new>`. The run comments on the completed issue
("Dependabot reused #168 for … after this issue was completed; #<new> tracks it now") and on the new one
("Follows #172, which #168 tracked before a change completed it"). The completed issue keeps its state, title, body
and board card.

Why: the completed issue's work (0.42.11 → 0.43.1) was done by website#190. 0.43.2 is a different piece of work. The
owner's rule is to reopen only for "we forgot something" on the same work. Reopening would rewrite a completed issue's
title and history, and move its Done card back to In Progress, which misreports what #190 did.

Alternative considered: reopen #172 and retitle it, as a relink does. Rejected by the owner. The comments give the
traceability a reopen would have kept.

### D2. The issue records its update. An old marker falls back to the title

`marker()` adds the update's `old` and `new` versions (null when the title couldn't be read). `read_marker()` reads
them when present. A present but non-string value is a `ReadError`, as for the other fields (the rule that a malformed
input is an error). When a marker has neither, the run reads them from the issue's title with the same `TITLE`
pattern used for pull requests. The App wrote that title from the pull request (`Update <dependency> from <old> to
<new>[ in <dir>]`). A relink rewrites the marker too, so a relinked issue records its new update.

Alternatives:
- Title only: a person may retitle an issue. The marker is the App's record and is hidden on the page, so it's the
  better source, with the title kept only for issues opened before this change.
- Compare the issue's close time with the pull request's `updated_at`: a label, a comment or the App's own
  description write also bumps `updated_at`, so it can't tell a reuse from any other change.
- Compare branch names: Dependabot kept `…/starlight-0.43.1` for the 0.43.2 update, so the branch doesn't change on
  reuse.

### D3. Same update means the same old and new versions

The pull request's current update (from its title) is compared with the issue's (D2) as the pair `(old, new)`. Equal
means a change took the update over, and the issue stays closed with nothing opened, as today. Different means a
reuse (D1). Comparing the pair rather than `new` alone also catches a reuse to the same target from a different base.
When either side's versions can't be read, the run doesn't guess: the issue stays closed, nothing is opened, and the
run reports the issue as unreadable and fails, so a person looks (spec scenario "An issue whose update can't be
told").

### D4. The newest issue naming a pull request is its issue

After a reuse, two App issues name #168: #172 (closed, completed) and the new one. `plan()` takes the
highest-numbered App issue whose marker names the pull request, not the lowest. Older ones that name it are left
alone. Neither is reused for another pull request, nor closed, nor counted as unlinked. The closing loop already
skips closed issues. An older *open* issue naming the same pull request (which the App never makes) is skipped, just
as an issue whose pull request is "linked to an older issue" is today.

### D5. The work is the `open` action, with a reason

The planner emits `Action("open", pull, None, security, override, follows=<completed issue>)`. `act()` makes the same
writes as any open, then the two comments. `misses()` counts it as event work, like any open. So the first run after
the merge reports website#168 as a missed event once (accepted by the owner, 2026-12-04): its event run did run, but
this rule didn't exist yet.

### D6. Split the module to stay under the size gate

The change takes `scripts/dependabot_issues.py` from 48,023 to about 52 KB, over the 49,152-byte limit
(`[size]` in quality-gates.toml). The gate's fix is to split the file, so two cohesive parts move out unchanged:
`dependabot_github.py` (the `gh api` reads and writes: `ReadError`, `GhResult`, `gh_json`, `write`, `comment`, and
`ORG` and `APP`) and `dependabot_tracking.py` (the missed-event tracking issue, dependabot-issues-on-events D4, D5).
`dependabot_issues.py` imports them, and the workflow still runs only it. The update-reading section stays: `guard.py`
names it as the source of its copies, and `guard.py` is delivered to troupe and website, so moving it would mean a
delivery.

Alternative: a `[size.allow]` ceiling. That needs the owner, and each entry stands for an open issue to split the file.

## Risks / Trade-offs

- [A takeover to a version *different* from Dependabot's, e.g. the change bumps to 0.43.0 while #168 says 0.42.11 →
  0.43.1, and Dependabot hasn't rewritten #168 yet] → The pair equals the issue's, so nothing happens until
  Dependabot rewrites or closes #168. The rewrite is then a reuse and gets its issue. Correct either way.
- [A person retitles an old-marker issue to something unreadable] → D3 reports it and the run fails. A person fixes
  the title, or closes the pull request. Old markers age out in 30 days.
- [One of the two cross-link comments fails to post] → The run fails and says so, but the next run finds the new
  issue open with its closing line and plans nothing, so the comment isn't retried. Accepted: the issue and the
  closing line, which the guard needs, are made first and kept. A failed run's log names the comment it couldn't
  post, for a person to add. Making the comments idempotent would mean reading every completed issue's comments on
  every run.
- [A reuse while the completed issue has aged out of the lookback] → No App issue names the pull request, so the
  existing `open` path opens one, with no `follows` comment. Correct, just without the link.

## Migration Plan

Merge. The next `dependabot-issues` run (Dependabot's dispatch, or the 04:37 UTC schedule) handles website#168 if it's
still open, and reports it once as a missed event. No `tofu/` change, no delivery, no plan to apply. Rollback is a
revert. Issues opened by the new path stay valid under the old code, which ignores the extra marker fields, and their
markers name the pull request as before.
