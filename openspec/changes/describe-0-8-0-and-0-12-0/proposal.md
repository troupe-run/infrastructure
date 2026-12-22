# Proposal

Issue: #635.

## Why

0.8.0's scope was settled in troupe's 0.8.0 scoping (owner, 2026-12-22, decisions on troupe-run/troupe#881). Fork and
join left 0.8.0 (troupe-run/troupe#145, parked), and exit-driven loops moved into it (troupe-run/troupe#146). So 0.8.0's
description ("In parallel: flows fork into tasks that run at once, and join again") and 0.12.0's ("Loops: part of a
flow repeats until a condition holds, such as a gate passing") no longer say what those releases deliver. 0.12.0 now
holds check steps (troupe-run/troupe#894). troupe.run/status/ shows both descriptions.

## What Changes

- **0.8.0's description becomes the owner's wording** (2026-12-22, in #635's body): "Flow graph: each step is a task
  for a role, done by a person or an agent; approvals and escalation are routes between steps". That's the entry
  with key `0.7.0` and title `0.8.0` in `tofu/milestones.json`.
- **0.12.0's description becomes the owner's wording**: "Checks: steps troupe decides itself, such as tests passing,
  so a loop repeats until one passes". That's the entry with key `0.11.0` and title `0.12.0`.
- Neither text has an apostrophe or a straight quote, so the milestones check accepts both as they are. Every other
  milestone, and these two milestones' other fields, stay as they are.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This changes declared data, not a requirement. The milestones spec already covers a declared description
changing ("A declared description changes") and the website rebuild that follows ("A change to the milestones
rebuilds troupe.run"), so `.openspec.yaml` sets `skip_specs: true`.

## Impact

- `tofu/milestones.json`: two lines, one `description` in each of the two entries.
- GitHub, after the owner approves the plan: `0 to add, 10 to change, 0 to destroy`. Milestones 0.8.0 and 0.12.0 are
  updated in place in each of the five repositories the file declares: troupe, infrastructure, website, `.github` and
  claude-plugins. Only `description` changes. Nothing is created, destroyed or replaced, and no issue changes
  milestone.
- troupe.run/status/: the website's build reads `tofu/milestones.json` from infrastructure's `main`
  (troupe-run/website `scripts/roadmap-lib.mjs`). The merge dispatches a website deploy, so the page shows the new
  wording once that deploy finishes, and doesn't wait for the apply.
- Nothing else pins the old text. A `git grep` of troupe, infrastructure, website and claude-plugins `main`
  (2026-12-22) finds it only in `tofu/milestones.json` and in an archived change
  (`2026-12-21-close-0-7-0`), which stays as written. The website's `tests/fixtures/milestones.json` doesn't carry
  either text.
- The drift check stays green once the apply has run.
