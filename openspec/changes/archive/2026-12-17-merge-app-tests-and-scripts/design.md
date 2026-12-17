# Design

## Context

`scripts/auto_merge.py`'s `size` condition sums `additions + deletions` over the pull request's files, leaving out
`generated` and `prose` (config lists), and compares it with `max_lines`. Its `protected` condition matches each
changed path (and a rename's old path) against `Rules.protected`, the defaults' entries followed by the repository's
own, plus the repository's `.github/guard-delivery.json`. infrastructure is the delivered files' source and has no such
list, so its delivered sources are protected only through config: the defaults name `scripts/guard.py`,
`scripts/guard_pytest.py`, `scripts/quality_gates.py` and `scripts/check.py`, and infrastructure's own table names
`scripts/**`.

The calibration, owner-approved on 2026-12-17 (the plan on #587's thread through the coordinator):

- The org's last 100 merged pull requests, counted with this design's `tests` patterns: 21 had over 800 counted lines.
  Counting source only, 10 of them are within 800 (troupe#735 and #803 have no source at all). A strictly test-only
  rule would have passed 2.
- troupe#796, named on #586, was refused in 14 runs (2026-12-15/16) for `max complexity 16 > 15; complexity increase
  41 > 40`, never for lines: 157 source lines and 499 test lines. It stays refused, and is this change's fixture for
  "complexity still applies".
- Every file under `scripts/` was classified by what its code can reach: delivered (`tofu/guard_delivery.tf`), run in
  a workflow job holding a write token or an App's key, run in a job with secrets in its env (the tofu plan and apply
  jobs) or reading 1Password, imported by a protected script, deciding whether a required check passes or is skipped,
  or enforcing a workflow security property. Five files and the tests have none of these. The table is
  `docs/protected-scripts.md`.

## Goals / Non-Goals

**Goals:**

- Test lines never count toward `max_lines`, in every repository, with no limit of their own.
- infrastructure's tests and its few inert scripts qualify; everything else in `scripts/` stays protected, and a new
  script is protected by default.
- The written list can't drift from the code: the check derives the facts and compares.

**Non-Goals:**

- Changing what complexity measures: it still excludes `complexity_exclude`, which already leaves out Python tests.
- Changing what troupe, website or claude-plugins protect. Their tables gain nothing; `unprotected` is used by
  infrastructure only.
- `.gitattributes` (#603).

## Decisions

### D1. Test lines leave the line count; test files stay in the file count

`size` splits the counted (non-generated, non-prose) files into tests and source. Only source lines are compared with
`max_lines`; the summary reads `lines 157/800 (+499 test), files …`. `max_files` still counts every non-generated
file, tests included, so a pull request touching 40 test files still waits (the "similar line in many files" case).

A file is a test only when its path, and its previous path on a rename, both match `tests`. A source file moved into
`tests/` counts as source, so a rename can't launder source lines.

Alternatives: a strictly test-only rule (owner chose against it: 2 of 21 instead of 10 of 21); a separate
`max_test_lines` (owner, 2026-12-17: no cap; Claude's review reads every changed file whole, and `max_files` stays).

### D2. `tests` is a defaults list

```toml
tests = ["**/tests/**", "**/test_*.py", "**/*_test.py", "**/conftest.py", "**/__tests__/**",
         "**/*.test.ts", "**/*.test.tsx", "**/*.spec.ts", "**/*.spec.tsx"]
```

It covers troupe (`packages/*/tests/`), website (`tests/e2e/*.spec.ts`, `tests/unit/`), and infrastructure and
claude-plugins (`scripts/tests/`). It's a defaults key only, required like the other lists, so `_keys` refuses it in a
repository's table. Protection is judged before size and independently: troupe's `**/*credential*.py` still protects
a credential test.

### D3. `unprotected` lifts a repository's own entries only

`Rules` keeps the defaults' entries (`default_protected`) and the repository's own (`own_protected`) apart, and gains
`unprotected`. `is_protected(path)` is: a default entry matches, or an own entry matches and no `unprotected` entry
does. The delivered list is checked separately, as now, so `unprotected` can't lift a delivered file. The Dependabot
path's proven-file exemptions keep their meaning: an exemption that leaves only own entries applies `unprotected` to
them the same way.

`parse_config` refuses, naming `repositories.<name>.unprotected`: the key in a table without `protected`; a
non-list or non-string entry (the existing `_strings`); and an entry with no glob character that a default entry
matches (`scripts/guard.py`), because it would silently do nothing. A glob entry that overlaps a default entry is
legal and harmless (D3's rule ignores it for those paths); the check in D5 catches an entry that lifts nothing.

Alternative: replace `scripts/**` with an explicit protected list of 44 files. Rejected (owner, 2026-12-17): every
future script would start unprotected.

### D4. infrastructure's table

```toml
protected = ["tofu/**", "oob/**", "org-profile/**", "auto-merge.toml", "scripts/**", ".agents/skills/**"]
unprotected = ["scripts/tests/**", "scripts/claude_settings.py", "scripts/dependabot_config.py",
               "scripts/generated_files.py", "scripts/mutation_locator_check.py", "scripts/watched-schedules.json"]
```

`claude_settings.py` and `dependabot_config.py` are generators run by hand; what they write is under `tofu/**`, which
stays protected, so changing a generator alone changes nothing delivered. `generated_files.py` writes `.gitattributes`
marks (that file's own protection is #603). `mutation_locator_check.py` is a developer's check of mutmut's diffs.
`watched-schedules.json` is the list of workflows whose schedules `watch_schedules.py` watches. That script is
protected and reads the file at run time, so an auto-merged edit changes what the watch reports on, though it runs
no code; the owner accepted it unprotected (2026-12-17, the plan's note 3).

`.agents/skills/**` is new. Building D5 found that `tofu/guard_delivery.tf` delivers eleven OpenSpec skill files from
there to every target, and nothing protected them here (infrastructure, as the source, has no delivered list). They're
protected here because the rule the owner approved for #587 is that what's delivered stays protected; it only adds
protection, so it needed no decision of its own (coordinator, 2026-12-17).

### D5. Tests keep the list honest, from the repository

A new test module, `scripts/tests/test_auto_merge_protected_scripts.py`, reads the committed config and the tree:

- **Delivered:** every path `tofu_text.delivered_files(tofu/guard_delivery.tf)` gives is protected, whether the
  `unprotected` list would lift it or no entry names it, so a newly delivered file can't start unprotected.
- **Workflows:** no `.github/workflows/*.yml` names an unprotected `scripts/` file.
- **Imports:** no protected `scripts/*.py` imports an unprotected module (read with `ast`, top-level and nested
  imports alike).
- **Lifts something:** each `unprotected` entry matches at least one tracked file that an own entry protects and no
  default entry does.
- **The doc:** `docs/protected-scripts.md` has one row per file directly in `scripts/` and one for `tests/`; its
  "Protected" column agrees with `Rules.is_protected` for each, and it names no file that doesn't exist.

The doc's reasons are prose for people; the test holds its yes/no to the rule, so the table can't claim a protection
the config doesn't give.

### D6. The protected-path requirements become their own capability

`auto-merge`'s spec is 37 KB of the 48 KB gate. "Nothing protected changes" and the claude-plugins and release
requirements move, word for word, to `auto-merge-protected`, with the three new ones. Citations that name the moved
requirement ("spec: auto-merge, Nothing protected changes") are updated to the new capability.

### D7. The config reader moves to `auto_merge_config.py`

With `tests` and `unprotected`, `scripts/auto_merge.py` grew past the 48 KB size gate (51,592 bytes). The config
section (the keys, `Limits`, `Rules`, `Config`, `parse_config`, `read_config`) moves unchanged into
`scripts/auto_merge_config.py`, and `auto_merge` re-exports its names, so callers and tests keep `am.Rules` and
`am.read_config`. The new file is protected by `scripts/**`, like every script.

## Risks / Trade-offs

- **Tests run on members' machines.** infrastructure's tests run in each member's commit hook with their own `gh`
  login. troupe's tests are already unprotected on the same terms, and Claude's review reads every changed test file
  in full. Accepted in #427 ("leave tests and read-only helpers unprotected").
- **A large test-only pull request** can now be queued at any size. The review's own completeness check (every changed
  source and test file read in full) still has to pass, and the file limit still applies.
- **A glob in `unprotected` could reach further than meant.** The infrastructure entries are literal paths and one
  directory, and D5's doc check names every file's resulting state.
- **The workflow check is textual.** A workflow that runs a script through a variable would be missed. Today every
  workflow names its scripts literally; the classification in the doc was checked by hand as well.

## Migration Plan

Merge, then the next auto-merge run reads the new config from main. No delivered file changes, so no `guard_targets`
target (troupe, website, claude-plugins) is touched; the plan is expected to show no changes. Rollback is a revert of
`auto-merge.toml`'s two keys, which the owner merges.
