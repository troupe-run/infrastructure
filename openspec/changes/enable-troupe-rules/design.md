# Design

## Context

`tofu/claude-plugins.json` is the one policy. `scripts/claude_settings.py` reads it with this repository's
hand-edited hooks and writes `.claude/settings.json` here plus `tofu/claude-settings/<target>.json` for each guard
target. `tofu/guard_delivery.tf` delivers each target's file as its `.claude/settings.json`
(plugin-settings-531, design D1 to D4). Every entry already declares the `troupe-run` marketplace, from
`troupe-run/claude-plugins` with `autoUpdate`, because the generator writes the same marketplace into every file.
Read on 2026-12-28: that marketplace's `marketplace.json` on `main` lists `troupe-rules` at 0.2.0, released as
`troupe-rules-v0.2.0`.

`problems()` checks the `marketplace` and `repositories` keys today, and ignores any other top-level key.

## Goals / Non-Goals

**Goals:** `troupe-rules` enabled in all four repositories, and a policy that can't drop it from a governed
repository without the check failing.

**Non-Goals:** installing the plugin for anyone (spec: "Enabling a plugin installs nothing"); changing the rules
themselves, which live in troupe-run/claude-plugins; changing the hooks.

## Decisions

### D1. A `required` list in the policy, and entries still list each plugin

The policy gains `"required": ["troupe-rules"]`, and each repository's entry also lists `troupe-rules` itself. The
check fails when an entry leaves a required plugin out. The owner chose to enforce it (2026-12-28, asked during
propose).

- *Why in the policy, not a constant in the script:* the decision about which plugins are org-wide then sits in one
  named place, next to the per-repository lists, and changing it is a data change on the owner's plan route.
- *Why entries still list it (alternative: merge `required` into every entry when generating):* each entry then
  reads as exactly what its repository enables, and the generator stays as it is. The cost is one repeated name per
  entry, which the check keeps consistent.
- `required` is optional: when it's absent, nothing is required. A present `required` that isn't a list of bare,
  non-empty, unique names is an error, as an entry's list is.

### D2. Unknown top-level policy keys are an error

`problems()` refuses any top-level key other than `marketplace`, `repositories` and `required`, naming it. Without
this, a misspelt `required` would read as absent and require nothing: a malformed input falling through to the
default.

### D3. Plugin order

`enabledPlugins` follows each entry's list order. `troupe-rules` is appended to each list, which is also name order,
so every generated file's existing lines stay where they are and the diff of each is one added line (and a comma).

## Risks / Trade-offs

- [A contributor hasn't installed the plugin] → The rules don't load in that clone, silently. The docs give the
  install command, and the after-delivery check in tasks.md looks for the rules in a new session in each repository.
- [The plugin is broken in a later release] → Every session in every repository is affected. Mitigation: a
  contributor sets `"troupe-rules@troupe-run": false` in `.claude/settings.local.json` (docs/claude-plugins.md);
  the org-wide fix is a plugin release, not a change here.
- [The hook's output nears Claude Code's 10,000-character context limit] → That's claude-plugins' check (it keeps
  the output under 9,000), not this repository's.

## Migration Plan

1. Merge here. This repository's `.claude/settings.json` changes on merge.
2. The `tofu` workflow plans the delivery once the `delivery preview`, CI on all three OSes and `guard` have passed
   for the merge commit. The plan should be `0 to add, 3 to change, 0 to destroy`: one in-place update of
   `github_repository_file.guard` for `.claude/settings.json` in each of **troupe**, **website** and
   **claude-plugins**, each to the sha256 of its file under `tofu/claude-settings/`.
3. The owner approves the apply. The App commits each file to its repository's `main`.
4. Rollback: revert this change's commit and deliver again; the plan then shows the same three files going back.
