# Proposal

## Why

#577 added `skill-links`, and let the `/openspec` router's `.claude/skills/openspec` link be missing
(`SKILL_LINKS_PENDING`) until troupe, website and claude-plugins each added it. Their follow-ups (troupe#818,
website#232, claude-plugins#15) have merged, and each `main` now has the link and `skillsScope: project` in
`openspec/config.yaml`. The exemption has done its job, and a repository could still lose either without the guard
noticing (#579; openspec-2-4-1 design D10).

## What Changes

- **No pending links.** `SKILL_LINKS_PENDING` in `scripts/guard.py` is emptied, so a missing `.claude/skills/openspec`
  fails like any other skill's link. The mechanism stays, empty, for the next new skill.
- **Check `skillsScope: project`.** A new rule in the delivered guard check, `skills-scope`, fails a head commit in a
  repository with an `openspec/` root whose `openspec/config.yaml` is missing, has no top-level `skillsScope`, has it
  more than once, or sets it to anything but `project`. The refusal names the file, what it found, and the line to
  put there (owner, 2026-12-15). Checked only on GitHub, so it isn't overridable, like `skill-links`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `guard-delivery`: `skill-links` names no pending skill, so the router's link is required; and the guard check
  fails when a repository's `openspec/config.yaml` doesn't say `skillsScope: project`.

## Impact

- Changed here: `scripts/guard.py` (`SKILL_LINKS_PENDING` emptied, the `skills-scope` rule) and its tests,
  `docs/development-workflow.md` (the rules table), `docs/tool-versions.md`.
- Delivered to troupe, website and claude-plugins, straight to `main` after the owner approves the plan:
  `scripts/guard.py` only. No file joins or leaves the delivered list, so no `.github/guard-delivery.json` changes.
- Before the pull request, both checks run read-only against each target's current `main` and this repository's,
  and pass.
- Rollback: revert the merge and deliver again.
