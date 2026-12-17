# Proposal

## Why

The 0.6.0 time sweep (2026-12-16) found two more ways the safe-PR rule refuses pull requests it should queue (#427,
items 1 and 2):

- **#586.** Lines of tests count toward the 800-line limit like source. troupe#735 (1,442 lines) and troupe#803
  (1,273) changed no source at all, and troupe#524 and #540 (about 2,100 and 1,840 lines) only added unit tests, yet
  each waited for the owner on `lines > 800` alone. Of the org's last 100 merged pull requests, 21 were over the
  limit, and 10 of those had under 800 lines of source.
- **#587.** infrastructure protects `scripts/**`, every script and test, so almost nothing here qualifies: protected
  paths were the App's reason for 27 owner-queued pull requests (103 hours), and infrastructure had 8 of 48 queued by
  the App.

The owner decided both on 2026-12-17: test lines don't count toward the line limit and have no limit of their own,
and infrastructure's scripts stay protected unless a written, checked list says otherwise.

## What Changes

- A new config list, `tests`, names test files in every repository's layout. The line limit counts only lines outside
  tests (and outside generated files and prose, as now); test lines are reported, never limited. Test files still
  count toward the file limit, and the complexity limits still apply to every source function a pull request
  touches. troupe#796, refused for complexity 16 > 15, stays refused.
- A repository's table may give an `unprotected` list, which lifts only that table's own `protected` entries: never a
  default entry (the guard, the check, `.github/**`, …) and never a delivered file. A new file under a protected
  directory therefore stays protected until someone lists it, in a pull request the owner merges.
- infrastructure keeps `scripts/**` protected and lists as unprotected only `scripts/tests/**` and four scripts and
  one data file that hold no credential, deliver nothing, run in no workflow and aren't imported by a protected script:
  `claude_settings.py`, `dependabot_config.py`, `generated_files.py`, `mutation_locator_check.py` and
  `watched-schedules.json`. It also protects `.agents/skills/**`, the OpenSpec skills it delivers, which nothing
  protected (found while building this; what's delivered stays protected).
- `docs/protected-scripts.md` lists every file in `scripts/`, protected or not, with the reason. Tests derived from the
  repository fail if a delivered file isn't protected, if an unprotected file is run by a workflow or imported by a
  protected script, if an
  `unprotected` entry lifts nothing, or if a file in `scripts/` is missing from the doc.
- Out of scope, filed as #603: `.gitattributes` isn't protected anywhere, though its `generated-by` marks make Claude's
  review skip a file.

## Capabilities

### New Capabilities

- `auto-merge-protected`: what the safe-PR rule treats as protected. "Nothing protected changes" and the claude-plugins
  and release-configuration requirements move here from `auto-merge` word for word, beside the new `unprotected` list
  and infrastructure's protected scripts, so `auto-merge` stays under the size limit (split rather than raise, as
  merge-app-reruns-and-actions did).

### Modified Capabilities

- `auto-merge`: test lines leave the line limit, the config gains `tests` and a repository's `unprotected`, and the
  three protected-path requirements are removed, moved to `auto-merge-protected`.

## Impact

- `scripts/auto_merge.py` (config, the size and protected conditions) and its tests, with recorded shapes of troupe#735,
  troupe#771 and troupe#796 under `scripts/tests/fixtures/auto_merge/`, and a new structural test.
- `auto-merge.toml`: `[defaults] tests` and `[repositories.infrastructure] unprotected`. It and `scripts/**` are
  protected, so the owner queues this pull request.
- `docs/protected-scripts.md` (new), `docs/pull-requests.md`; the spec citations naming "Nothing protected changes"
  name `auto-merge-protected`.
- The plan: `auto-merge.toml` and `scripts/auto_merge*.py` start one, and neither is an OpenTofu input or a delivered
  file, so it's expected to show no changes. No `guard_targets` target is touched.
- Behaviour on GitHub: from the merge, the App queues pull requests whose source is within the limits however many
  test lines they add, in all four repositories, and infrastructure pull requests that change only unprotected
  paths, where each repository's `AUTO_MERGE` switch says "on".
