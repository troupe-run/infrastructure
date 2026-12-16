# Design

## Context

`skill-links` (`scripts/guard.py`, openspec-2-4-1 D9, D10) reads the head commit's tree and runs in the guard's
GitHub check after `openspec-strict` and `capability-label`. It takes a `pending` set, defaulting to
`SKILL_LINKS_PENDING = frozenset({"openspec"})`. See proposal.md for why both parts land now. The guard is standard
library only, so it has no YAML parser.

## Goals / Non-Goals

**Goals:** the router's link is required everywhere; each OpenSpec repository's config keeps the skills in the
repository; both judged alike on every OS.

**Non-Goals:** checking the rest of `openspec/config.yaml` (OpenSpec validates its own config); a local hook for
either rule; changing which files are delivered.

## Decisions

**D1. Empty the set, keep the mechanism.** `SKILL_LINKS_PENDING` becomes `frozenset()`. The `pending` parameter and
its note stay, so the next new skill that OpenSpec adds can be delivered ahead of its links the same way
(`docs/tool-versions.md`, step 4). Removing the mechanism would mean adding it back then. The test that pinned the
set's contents now pins it empty, and the pending scenario is tested through the parameter, as before.

**D2. A rule of its own, `skills-scope`.** Not folded into `skill-links`: a refusal under `skill-links` says to add a
symlink, and a config line is a different fix. Like `skill-links`, it's checked only on GitHub (so not overridable)
and reads the head commit (`git ls-tree` for `openspec/`, `git show <head>:openspec/config.yaml`), not the working
tree, so a run judges the commit it names.

**D3. Read the line, not the YAML.** With no YAML parser, the rule looks for top-level lines: `skillsScope` at column
0, then optional spaces, `:`, and the value. An indented line (inside `context: |`, say) isn't top-level, and isn't
counted. The value has a trailing ` #` comment and surrounding spaces removed, and one pair of matching quotes, so
`skillsScope: "project"` passes, as YAML reads it alike. Zero lines is "missing", two or more is "more than once"
(even if they agree: YAML would keep only the last, so a later edit to the first would silently do nothing), and any
other value is named. That is how `openspec init --scope project` writes it, and how all four repositories hold it.
Alternative: a small YAML subset parser. It would be more code to review for one key whose shape OpenSpec writes.

**D4. Which repositories it judges.** One whose head commit has an `openspec/` tree, as `openspec-strict` judges one
with an `openspec/` root. With `openspec/` but no `config.yaml`, it fails: OpenSpec would then fall back to asking
where the skills go, which is the question the setting exists to answer. Every governed repository has the file.

**D5. Proved against the four `main`s before the pull request.** Both rules run, from this branch's `guard.py`,
read-only against each target's `origin/main` (troupe, website and claude-plugins, from their clones under
`~/Projects/troupe/`) and against this repository, which is governed the same way. Any failure stops the change.

## Risks / Trade-offs

- [A repository's `main` drifts before the delivery lands] → D5 is re-run just before asking for the plan's approval;
  a failure there is fixed in that repository first.
- [D3 misses an exotic but valid YAML spelling, such as a flow mapping] → the refusal names the file and the exact
  line to write; OpenSpec itself writes the plain form.

## Migration Plan

Merge, then the owner approves the delivery plan, which updates `scripts/guard.py` on troupe's, website's and
claude-plugins' `main`. Rollback: revert and deliver again.
