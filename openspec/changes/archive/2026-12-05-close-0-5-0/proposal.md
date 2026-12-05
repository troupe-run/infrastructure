# Proposal

Issue: #474.

## Why

troupe 0.5.0 ("A sequence") is being released. Its last step is troupe-run/troupe#642, which removes the 0.5.0 bundle
repair's `release-as` and `bootstrap-sha` once `troupe-run-v0.5.0` is out, so that the next bundle release isn't
silently skipped. Once that has merged and 0.5.0 has no open issues in troupe, infrastructure or website, the org's
guide says what happens next ("When a milestone closes", #226, #229): a pull request closes the milestone, its plan
lists every open issue with no milestone, and each of those gets an outcome so none is forgotten. 0.4.0 was closed the
same way (#423, #424, change `2026-11-27-close-milestone-0-4-0`).

0.6.0's scope has also changed since it was described: it is now about cues, a run that can pause and carry on. Its
description is updated in the same change, so troupe.run/status/ shows the release in progress with what it now
delivers.

## What Changes

- **0.5.0's `state` becomes `closed`** in `tofu/milestones.json`. That's the entry with key `0.4.0` and title `0.5.0`
  (the renumbering for troupe#139 moved the titles, #128). Anything that reads the file goes by the title.
- **0.6.0's `description` becomes** "Cues: a run can pause and carry on. Tools a flow runs as steps and an agent can
  call (starting with wait), and questions with a structured brief, asked by an agent or a flow". That's the entry
  with key `0.5.0` and title `0.6.0`. It has no straight quotes, so the declaration check accepts it as it is.
- Every other milestone, and these two milestones' other fields, stay as they are.
- **The apply updates both milestones in place** in each of the four managed repositories (troupe, infrastructure,
  website and `.github`), and nothing else. 0.5.0's issues keep it (spec: milestones, "A release ships", "A declared
  description changes").
- **The plan lists the open issues with no milestone** for troupe, infrastructure and website, leaving `.github` out
  because it has issues turned off (spec: milestones). CI's list is the evidence (#261).
- **The owner gives each listed issue an outcome** before the merge: into a milestone because it's now needed,
  labelled `parked` with a reason to come back, or closed as not planned. The outcomes are recorded on #474.
- **troupe.run/status/ shows 0.5.0 under its released versions, and 0.6.0's new description**, once the merge's
  dispatched website deploy has run (spec: milestones, "A change to the milestones rebuilds troupe.run").

Out of scope:

- Carrying out an outcome beyond a milestone, label or close on the issue itself. Work an outcome starts is its own
  issue.
- Changing any other milestone's description or title.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The milestones spec already covers closing a release's milestone, changing a declared description, and the list
a closing plan shows, so `.openspec.yaml` sets `skip_specs: true`.

## Impact

- `tofu/milestones.json`: two lines, 0.5.0's `state` and 0.6.0's `description`.
- GitHub, after the owner approves the plan: eight milestones updated in place, two in each managed repository. 0.5.0
  changes only `state` to closed, and 0.6.0 only `description`. Nothing is created, destroyed or replaced, and no
  issue changes milestone.
- The release in progress (the lowest open milestone) becomes 0.6.0, so a Dependabot security update's issue gets
  0.6.0 from the merge on (spec: dependency-updates). `scripts/tests/test_dependabot_issues.py` pins today's release in
  progress, and that pin moves from 0.5.0 to 0.6.0.
- troupe.run/status/: 0.5.0 moves to the released versions, and 0.6.0 shows its new description, after the dispatched
  deploy.
- The drift check stays green: a closed declared milestone is still declared, and the description is the declared one
  once applied.
- #474 is closed by this change's pull request once the outcomes are recorded.
