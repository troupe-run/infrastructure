# Proposal

## Why

Auto-merge refuses a Dependabot minor or patch update as unreadable when Dependabot's commit metadata gives no
`update-type` (#467). Dependabot leaves it out for requirement-range updates and for indirect dependencies, so these
are a known shape of its metadata, not a malformed one. auto-merge run 47097649869 (2026-12-03) refused two that the
owner's 2026-11-28 decision (#427 item 3: Dependabot minor and patch qualify) covers:

- **troupe#619**, uv-build's requirement from `>=0.13.8,<0.14` to `>=0.13.10,<0.14` in fifteen packages'
  `[build-system] requires`, metadata `dependency-type: direct:development`. No lockfile changes.
- **website#185**, fast-xml-parser 5.12.0 to 5.12.1 in `package-lock.json` only, metadata `dependency-type:
  indirect`.

## What Changes

- A missing `update-type` is read as "Dependabot didn't say". A present one that isn't `version-update:semver-major`,
  `-minor` or `-patch` is still unreadable, and still refuses.
- With no `update-type`, the kind comes from the versions alone, by the rule's existing counting (0.y = minor, owner
  2026-12-01): the move of each changed lockfile that lists the dependency, and the move of each changed manifest
  specifier for it, bound by bound. The largest of them is the kind. Nothing to read it from is unreadable.
- Dependabot's own version must still agree: the lockfile's new version when a lockfile moves the dependency (as
  today), otherwise a bound of every changed specifier. troupe#620's 3.59.0 against a lockfile's 3.60.0 stays a
  refusal.
- `[build-system] requires` in `pyproject.toml` counts as a dependency list, so a version-only change to it passes
  the "dependency versions only" check like `[project] dependencies` does. troupe#619 changes only that list.
- With `update-type` present, nothing changes: the lockfile versions decide, and must agree with it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: the requirement "On the Dependabot path only a minor or patch update qualifies" reads the kind from
  the versions when Dependabot gives no update type; "On the Dependabot path only dependency versions change" counts
  a `pyproject.toml`'s build requirements as a dependency list.

## Impact

- `scripts/auto_merge_dependabot.py` (metadata reader, the update condition, the pyproject reader) and
  `scripts/tests/test_auto_merge_dependabot.py`, with two new recorded fixtures: troupe#619 and website#185.
- No config, workflow or OpenTofu change. `dependabot-dispatch.yml` (#466, in flight elsewhere) isn't touched.
- Live proof after merge: troupe#619 and website#185, which the owner is holding open, queue on auto-merge's next
  run.
