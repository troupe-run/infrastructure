# Proposal

Issue: #607.

## Why

troupe 0.6.0 ("Cues") is released: troupe, protocol and every component were tagged on 2026-12-17. Its last step is
the troupe-run 0.6.0 bundle release, troupe-run/troupe#837. Once that has merged, its install check is green, and 0.6.0
has no open issues in any managed repository, the org's guide says what happens next ("When a milestone closes", #226,
#229). A pull request closes the milestone, and its plan lists every open issue with no milestone. Each of those gets an
outcome, so none is forgotten. 0.4.0 and 0.5.0 were closed the same way (#423, #424, change
`2026-11-27-close-milestone-0-4-0`; #474, #475, change `2026-12-05-close-0-5-0`).

0.7.0 is next, so troupe.run/status/ shows it as the release in progress. Its description is redrafted from
troupe-run/troupe#44, #61 and #148 (roles and identity), and from 0.6.0's decision that every question has a role.

## What Changes

- **0.6.0's `state` becomes `closed`** in `tofu/milestones.json`. That's the entry with key `0.5.0` and title `0.6.0`
  (the keys lag the titles by one since the renumbering for troupe#139, #128). Anything that reads the file goes by the
  title.
- **0.7.0's `description` becomes the wording the owner agrees** during apply. That's the entry with key `0.6.0` and
  title `0.7.0`. The draft is: "Roles: config names people, the identities that are them (git email, OS login,
  TROUPE_ACTOR) and the roles they hold. A question, gate or escalation reaches whoever holds its role, and lineage
  records which person answered, in which role". Whatever is agreed has no straight quotes, so the declaration check
  accepts it as it is.
- Every other milestone, and these two milestones' other fields, stay as they are.
- **The apply updates both milestones in place** in each of the five managed repositories: troupe, infrastructure,
  website, `.github` and claude-plugins (added since 0.5.0 closed, by change `claude-plugins-repo`). Nothing else changes. 0.6.0's
  issues keep it (spec: milestones, "A release ships", "A declared description changes").
- **The plan lists the open issues with no milestone** for troupe, infrastructure, website and claude-plugins. It
  leaves `.github` out because that repository has issues turned off (spec: milestones). CI's list is the evidence
  (#261).
- **The owner gives an outcome to each listed issue that was opened since 0.6.0 was scoped**, before the merge. The
  scoping was the owner's decisions on troupe-run/troupe#640, on 2026-12-05. An outcome is one of: into a milestone,
  because it's now needed; labelled `parked`, with a reason to come back; or closed as not planned. Issues that #423 or
  #474 already gave an outcome keep it unless the owner says otherwise. The outcomes are recorded on #607.
- **troupe.run/status/ shows 0.6.0 under its released versions, and 0.7.0's new description**, once the merge's
  dispatched website deploy has run (spec: milestones, "A change to the milestones rebuilds troupe.run").

Out of scope:

- Carrying out an outcome beyond setting a milestone, adding a label or closing the issue itself. Work that an outcome
  starts is its own issue.
- Changing any other milestone's description or title.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The milestones spec already covers closing a release's milestone, changing a declared description, and the list
a closing plan shows, so `.openspec.yaml` sets `skip_specs: true`.

## Impact

- `tofu/milestones.json`: two lines, 0.6.0's `state` and 0.7.0's `description`.
- GitHub, after the owner approves the plan: ten milestones updated in place, two in each managed repository
  (`0 to add, 10 to change, 0 to destroy`). 0.6.0 changes only `state` to closed, and 0.7.0 only `description`.
  Nothing is created, destroyed or replaced, and no issue changes milestone.
- The release in progress (the lowest open milestone) becomes 0.7.0, so from the merge on, a Dependabot security
  update's issue gets 0.7.0 (spec: dependency-updates). `scripts/tests/test_dependabot_issues.py` pins today's release
  in progress, and that pin moves from 0.6.0 to 0.7.0.
- troupe.run/status/: 0.6.0 moves to the released versions, and 0.7.0 shows its new description, after the dispatched
  deploy.
- The drift check stays green: a closed declared milestone is still declared, and once applied, the description is the
  declared one.
- This change's pull request closes #607 once the outcomes are recorded.
