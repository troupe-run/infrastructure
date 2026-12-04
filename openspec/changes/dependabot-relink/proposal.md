# Proposal: give a reused Dependabot pull request an issue again

## Why

On 2026-12-03 website#190 (Starlight 0.42.11 → 0.43.1, done by hand) merged at 13:39Z and closed website#172, the
issue for Dependabot's website#168. Two minutes later Dependabot rewrote #168 in place as "Bump @astrojs/starlight from
0.43.1 to 0.43.2". That is a new update on the same pull request number and the same branch
(`dependabot/npm_and_yarn/astrojs/starlight-0.43.1`), and its description has no `Closes` line. `dependabot-issues`
ran at 13:42Z and 14:55Z and added nothing. Its marker still names pull 168, and on purpose `plan()` leaves an issue
closed as completed alone while its pull request stays open ("A change took the update over"). So the guard's
`pr-closes-issue` fails #168, and the PR stays red until a person writes the line (#471).

The rule is right for the case it was written for: a change took the update over, and Dependabot is about to close
its pull request as up to date. It is wrong when Dependabot has *reused* the pull request for a newer version. The
run can't tell the two apart today, because neither the marker nor anything else it reads records which update the
issue was for.

## What Changes

- An App issue records the update it is for. New markers add the update's `old` and `new` versions. For a marker
  written before this change, the run reads them from the App's issue title (`Update <dependency> from <old> to
  <new>`), which is what #172 has.
- An open Dependabot pull request whose newest issue was closed as completed is compared with that issue's update.
  If the update is the same, nothing changes: the issue stays closed and the pull request waits for Dependabot to
  close it. If it differs, Dependabot reused the pull request, and the run **opens a new issue** for it (Task,
  `dependencies`, the board, a milestone only for a security update). It adds the pull request's `Closes #<new>`
  line and comments on each issue naming the other. It never reopens the completed issue (design D1, the owner's
  decision on 2026-12-04).
- When several of the App's issues name the same pull request, the newest one is the pull request's issue.
- An issue whose update can't be read (no versions in its marker, and a title the run can't read) stays closed. No
  issue is opened, and the run reports it and fails rather than guess.
- A test built from website#168's real pull request (its title, branch and description) and website#172's real body,
  title and closed state.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `dependency-updates`: "An update closed without merging closes its issue as not planned" says what happens when
  Dependabot reuses a pull request whose issue a change closed: the pull request gets a new issue. It narrows "A
  change took the update over" to the same update. A new requirement, "A Dependabot pull request reused for a newer
  update gets a new issue", holds the new behaviour, including that the newest issue naming a pull request is its
  issue.

## Impact

- `scripts/dependabot_issues.py`: the marker, `plan()`'s choice of issue for a pull request, a new `open` reason, and
  a comment on each issue. Its `gh` plumbing and the missed-event tracking issue move, unchanged, to
  `dependabot_github.py` and `dependabot_tracking.py`, to keep it under the size gate (design D6).
- `scripts/tests/test_dependabot_issues.py`, and a fixture of website#168 and #172 as GitHub returned them.
- Only infrastructure's `dependabot-issues` workflow runs the script. Nothing is delivered to troupe or website, and
  nothing in `tofu/` changes, so there's no plan to apply.
- The first run after the merge handles website#168 if it's still open. It last changed over an hour before that run,
  so the run also counts it as a missed event in the "Dependabot events missed" tracking issue, once (accepted by the
  owner, 2026-12-04).
