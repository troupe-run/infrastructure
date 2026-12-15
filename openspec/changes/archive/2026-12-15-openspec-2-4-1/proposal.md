# Proposal

## Why

Every governed repository runs OpenSpec 2.0.0 (`OPENSPEC_VERSION` in `.github/workflows/guard.yml`), and the latest
release is 2.4.1 (2026-12-12). Dependabot never proposed 2.1.0, 2.1.1, 2.2.0, 2.3.0, 2.4.0 or 2.4.1, because the pin
is a workflow `env` value, which Dependabot doesn't read. So the pin moves only when someone notices (#577). Each
repository also keeps its own copy of the skills OpenSpec generates, so moving the version has meant regenerating
them four times, and they could drift apart. The owner asked, 2026-12-15, to bring OpenSpec up to date, to make the
next bump visible, and to deliver the skills from here.

## What Changes

- **Pin OpenSpec 2.4.1 in `guard.yml`.** `OPENSPEC_VERSION` moves from `2.0.0` to `2.4.1`, and the delivery takes it
  to troupe, website and claude-plugins.
- **Re-capture `openspec-strict`'s fixtures with 2.4.1.** 2.4.1's report, exit status and error output over the same
  two trees match 2.0.0's apart from `durationMs`, so the guard's parsing doesn't change.
- **Regenerate this repository's OpenSpec files with 2.4.1.** `openspec update` rewrites the six skills
  (`.agents/skills/openspec-*/SKILL.md`) and adds the `/openspec` router skill (`.agents/skills/openspec/`, with three
  `references/`), linked from `.claude/skills/openspec`. `openspec init --scope project` records
  `skillsScope: project` in `openspec/config.yaml`, so no one is asked whether the skills move to a global folder.
- **Deliver the OpenSpec skills from here.** The six skills, the router and its references, and
  `.agents/skills/.openspec-target` (`claude own-files`) join the guard's delivered files. Each repository keeps its
  own `openspec/config.yaml` and its own `.claude/skills/` links: the links are symlinks, which delivery can't write.
- **Check each skill's link.** A new rule in the delivered guard check, `skill-links`, fails when a skill folder in
  `.agents/skills/` has no `.claude/skills/<name>` link to `../../.agents/skills/<name>`. Until each repository's
  follow-up adds the router's link, a missing `openspec` link is accepted (design D10).
- **Make the next bump visible.** A weekly scheduled check compares the pin with npm's latest `@fission-ai/openspec`
  and keeps one "OpenSpec pin is behind" issue on the troupe roadmap board: opened when the pin falls behind, and
  closed when it catches up.
- **Write the procedure down.** "Moving the OpenSpec version" in `docs/tool-versions.md` and the weekly
  issue's body say to run `openspec update` at the new version in a scratch copy of each repository and read the
  whole diff before moving anything.

What 2.1.0–2.4.1 change in `validate --strict`, from the release notes and a probe of each version (design D2):
2.1.1 refuses a MODIFIED requirement over 500 characters, which 2.0.0 accepted, and accepts YAML frontmatter at the
top of a delta spec, which 2.0.0 refused. No other release changes what `validate` accepts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `dependency-updates`: the OpenSpec pin, which Dependabot can't read, is checked against npm weekly, and a pin
  behind keeps one tracking issue on the board.
- `guard-delivery`: OpenSpec's generated skills are delivered with the guard's files, and carry no source note. The
  guard check fails when a skill folder has no link from `.claude/skills/` (here rather than in `development-workflow`,
  whose main spec is at its size ceiling).

## Impact

- Changed here: `.github/workflows/guard.yml`, `scripts/guard.py` (the `skill-links` rule) and its tests,
  `scripts/tests/test_guard_openspec.py` and its fixtures, `.agents/skills/` and `.claude/skills/openspec`,
  `openspec/config.yaml`, `tofu/guard_delivery.tf`, `docs/development-workflow.md`, the new `docs/tool-versions.md`
  (its tool-version sections, moved for the size gate), `quality-gates.toml`, `README.md`, and the new
  `.github/workflows/openspec-pin.yml`, `scripts/openspec_pin.py` and their tests.
- Delivered to troupe, website and claude-plugins, straight to `main` after the owner approves the plan:
  `.github/workflows/guard.yml` (`OPENSPEC_VERSION` only), `scripts/guard.py` (the new rule), the eleven files under
  `.agents/skills/` (the six skills rewritten, the router's four new, and `.openspec-target`, which changes only in
  claude-plugins), and each target's `.github/guard-delivery.json`, which now names them. Their
  `scripts/openspec_pinned.py` and `test_openspec_pinned.py` need no change. 2.4.1's `openspec validate --all --strict`
  passes on each governed repository's `main` and on every open pull request that touches `openspec/`.
- Follow-ups, one small pull request each in troupe, website and claude-plugins, blocked by #577: add the
  `.claude/skills/openspec` link and `skillsScope: project`. Then one here removes the router's exemption from
  `skill-links`.
- Rollback: revert the merge and deliver again. The skills go back to 2.0.0's content in every target.
