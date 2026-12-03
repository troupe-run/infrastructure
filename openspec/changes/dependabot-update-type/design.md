# Design

## Context

`scripts/auto_merge_dependabot.py` reads each commit's `updated-dependencies` block into `Update(name, version,
kind)`, where `kind` is Dependabot's `update-type`, required. The update condition then reads the dependency's old and
new versions from the changed lockfiles, counts them with `update_kind`, and requires the count to agree with `kind`
and with `dependabot.updates`. The manifest check (`versions_only`) proves each changed `pyproject.toml` or
`package.json` changes only named dependencies' specifiers; for `pyproject.toml` it reads `[project] dependencies`,
optional dependencies and `[dependency-groups]`, and treats anything else that changed as "more than its dependency
lists".

Both refused pull requests were recorded with `auto_merge.py judge <repo> <n> --every --tape` on 2026-12-03: only
"dependency versions only" and "the update" failed, each on the missing `update-type`.

## Goals / Non-Goals

**Goals:** judge the two real shapes (an indirect lockfile-only move, a range move in manifests only) by their
versions; keep every refusal that guards against a wrong reading.

**Non-Goals:** cross-checking manifest specifiers when Dependabot does give an `update-type` (today's lockfile check
stands); any change to which update kinds qualify; Actions updates.

## Decisions

### D1. Missing `update-type` is None; present but unreadable stays an error

`Update.kind` becomes `str | None`. `_update` still requires `dependency-name` and `dependency-version`, and still
raises on an `update-type` that doesn't match `version-update:semver-(major|minor|patch)`. Only its absence is
accepted. The summary shows such an update as `(no update-type)`. Alternative: infer from `dependency-type` (refuse
unless `indirect` or a range) - rejected, as it ties the rule to a second field whose values aren't documented, when
the versions are what decide anyway.

### D2. With no update type, every source of versions counts, and the largest move wins

For a dependency with `kind` None, the update condition reads:

- the lockfile move, as `_versions` reads it now, except that "no changed lockfile moves it" isn't yet an error;
- each changed manifest's specifier moves for it, from the manifest reader (D4).

Each specifier move pairs the old and new bounds by operator (Dependabot reorders them), as `range_kind` in
`dependabot_issues.py` does; every bound that changes is counted by `update_kind`, so it must be numeric and go up,
and a range whose operators differ, or that has `||`, is unreadable. The kind is the largest of the lockfile move and
every specifier move. No move from any source is unreadable.

Taking the largest, rather than trusting the lockfile alone, means a range widened to a new major (`<2` to `<3`)
counts as major even when the lockfile moves only a patch: the merge would let the next install take the major.
`update_kind`'s rules apply unchanged, so 0.y is minor (owner, 2026-12-01). The counting is written once more in
this module rather than imported from `dependabot_issues.py`, because it must raise the rule's `UnreadableError`
with a reason, where `range_kind` returns `unknown`; a property test checks the two agree wherever this one gives a
kind.

### D3. Dependabot's version must agree with a source

When a lockfile moves the dependency, its new version must equal Dependabot's `dependency-version` (unchanged). When
none does, the version must be one of the bounds of every changed specifier for it (troupe#619: `>=0.13.10`).
Otherwise the condition fails naming both, as it does today.

### D4. The manifest reader returns the moves, and reads `[build-system] requires`

`versions_only` keeps its contract (raise unless only named versions changed) and now also returns the specifier
moves it saw, each a `Move(name, old, new, python)`: the name as the manifest compares it (PEP 503 for a Python
requirement, exact for npm), which `Move.of` matches against Dependabot's name. The update condition calls it again
for the changed manifests when it needs moves; a manifest that can't be read is unreadable there too (the manifest
check reports it separately). `_python_lists` takes `build-system.requires` out like the other lists, so a change to it is
judged entry by entry, and a change to `build-backend` or any other key is still "more than its dependency lists".

## Risks / Trade-offs

- [A specifier the reader can't pair, e.g. npm `1.x` or `||`] → it's unreadable and refuses; the owner merges by
  hand, as before this change.
- [The manifest is read twice per pull request] → the files come from the clone through `pr.show`, which is cheap;
  not worth a cache in `auto_merge.py`.

## Migration Plan

None: the script runs from main on auto-merge's next run. Rollback is reverting the commit.
