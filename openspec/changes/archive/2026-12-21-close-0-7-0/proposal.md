# Proposal

Issue: #631.

## Why

troupe 0.7.0 ("Roles") is released: troupe-v0.7.0, protocol-v0.7.0, troupe-plugin-sdk-v0.5.0 and
troupe-store-text-v0.4.1 are tagged (release PR troupe-run/troupe#852), and the bundle pins moved in
troupe-run/troupe#879. Its last step is the troupe-run 0.7.0 bundle release, troupe-run/troupe#880
(troupe-run-v0.7.0). Once that has merged, its install check is green, and 0.7.0 has no open issues in any managed
repository, the org's guide says what happens next ("When a milestone closes", #226, #229). A pull request closes the
milestone, and its plan lists every open issue with no milestone. Each of those gets an outcome, so none is forgotten.
0.4.0, 0.5.0 and 0.6.0 were closed the same way (#423, #424; #474, #475; #607, #608, change
`2026-12-18-close-0-6-0`).

0.7.0's description names "git email, OS login, TROUPE_ACTOR" as the identities that are a person. Under
troupe-run/troupe#44, only emails identify a person, so the owner corrected the wording on 2026-12-21. The closed
milestone keeps its description on troupe.run/status/, so the correction lands with the close.

## What Changes

- **0.7.0's `state` becomes `closed`** in `tofu/milestones.json`. That's the entry with key `0.6.0` and title `0.7.0`
  (the keys lag the titles by one since the renumbering for troupe#139, #128). Anything that reads the file goes by the
  title.
- **0.7.0's `description` becomes the owner's wording** (2026-12-21): "Roles: config names people, the emails that are
  them and the roles they hold. A question, gate or escalation reaches whoever holds its role, and lineage records
  which person answered, in which role". It has no straight quotes, so the declaration check accepts it as it is.
- **0.8.0's description stays as it is** ("In parallel: flows fork into tasks that run at once, and join again"), since
  Decision troupe-run/troupe#839 is still open. Every other milestone, and 0.7.0's other fields, stay as they are.
- **The apply updates 0.7.0 in place** in each of the five managed repositories: troupe, infrastructure, website,
  `.github` and claude-plugins. Nothing else changes. 0.7.0's issues keep it (spec: milestones, "A release ships", "A
  declared description changes").
- **The plan lists the open issues with no milestone** for troupe, infrastructure, website and claude-plugins. It
  leaves `.github` out because that repository has issues turned off (spec: milestones). CI's list is the evidence
  (#261).
- **The owner gives an outcome to each listed issue that was opened since 0.7.0 was scoped**, before the merge. The
  scoping was the owner's outcomes on #607, on 2026-12-18. An outcome is one of: into a milestone, because it's now
  needed; labelled `parked`, with a reason to come back; or closed as not planned. Issues that #423, #474 or #607
  already gave an outcome keep it unless the owner says otherwise. The outcomes are recorded on #631.
- **troupe.run/status/ shows 0.7.0 under its released versions, with its corrected description, and 0.8.0 as the
  release in progress**, once the merge's dispatched website deploy has run (spec: milestones, "A change to the
  milestones rebuilds troupe.run").

Out of scope:

- Carrying out an outcome beyond setting a milestone, adding a label or closing the issue itself. Work that an outcome
  starts is its own issue.
- Changing any other milestone's description or title, 0.8.0's included.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The milestones spec already covers closing a release's milestone, changing a declared description, and the list
a closing plan shows, so `.openspec.yaml` sets `skip_specs: true`.

## Impact

- `tofu/milestones.json`: two lines, both in 0.7.0's entry: its `state` and its `description`.
- GitHub, after the owner approves the plan: five milestones updated in place, 0.7.0 in each managed repository
  (`0 to add, 5 to change, 0 to destroy`). Each changes only `state` to closed and `description`. Nothing is created,
  destroyed or replaced, and no issue changes milestone.
- The release in progress (the lowest open milestone) becomes 0.8.0, so from the merge on, a Dependabot security
  update's issue gets 0.8.0 (spec: dependency-updates). `scripts/tests/test_dependabot_issues.py` pins today's release
  in progress, and that pin moves from 0.7.0 to 0.8.0.
- troupe.run/status/: 0.7.0 moves to the released versions with its corrected description, after the dispatched
  deploy.
- The drift check stays green: a closed declared milestone is still declared, and once applied, the description is the
  declared one.
- This change's pull request closes #631 once the outcomes are recorded.
