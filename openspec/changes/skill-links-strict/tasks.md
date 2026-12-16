# Tasks

## 1. No pending skill links

- [x] 1.1 Empty `SKILL_LINKS_PENDING` in `scripts/guard.py` and update its comment; change the test pinning its
  contents to pin it empty, add a test that a missing `.claude/skills/openspec` fails under the default set, and keep
  the pending-parameter test; `uv run pytest scripts/tests/test_guard_skill_links.py` passes.
- [x] 1.2 Update the `skill-links` row in `docs/development-workflow.md` and step 4 of `docs/tool-versions.md` to say
  the set is empty and when a name may join it; the docs size gate passes.

## 2. The skills-scope rule

- [x] 2.1 Write tests first (`scripts/tests/test_guard_skills_scope.py`), one per scenario of "OpenSpec keeps its
  skills in the repository", plus quoted values, a trailing comment, an indented `skillsScope` inside a block, and a
  run of the GitHub check on a head missing the setting; see them fail.
- [x] 2.2 Add `SKILLS_SCOPE_RULE` to `RULES` and the `skills_scope` rule to the GitHub check in `scripts/guard.py`
  (design D2–D4); the tests from 2.1 pass, and `uv run scripts/check.py` passes.
  The CI-entry tests' repositories with `openspec/` now get the config `openspec init` writes
  (`Repo.change` in `conftest.py`, `ci_repo` in `test_guard_openspec.py`). Full check: 5140 passed, 25 skipped.
- [x] 2.3 Add the `skills-scope` row to the rules table in `docs/development-workflow.md`; the size gate passes.

## 3. Proof against the governed repositories

- [x] 3.1 Run `skill_links` and `skills_scope` from this branch, with the default pending set, against `origin/main`
  of troupe, website and claude-plugins (fetched, read-only) and this repository's `main`; record each repository,
  SHA and result here. All pass (design D5).
  Done 2026-12-16, with `SKILL_LINKS_PENDING` empty (a script calling `guard.skill_links` and
  `guard.skills_scope` from this branch on each SHA, read-only):
  - troupe `486c4466ac2c90a989855c14f082c692ddb50936`: skill-links pass; skills-scope pass
  - website `fe1c7c4c3804e810bad86d3208444fa249ec1616`: skill-links pass; skills-scope pass
  - claude-plugins `b204914eed727724c00f3fa71a370bad937d101d`: skill-links pass; skills-scope pass
  - infrastructure `db2074fb5634692fc6526570c954ec8a1d29d56d`: skill-links pass; skills-scope pass
  - Control: troupe `415c1a8e208cffa28bbaa5a48622b8c97927ff25`, the parent of its follow-up, fails both
    (`.claude/skills/openspec is missing`; `openspec/config.yaml has no top-level skillsScope`).
- [x] 3.2 Name the delivered files that change (only `scripts/guard.py`) in the pull request, and that the delivery
  lands on the three `main`s with no pull request once the owner approves the plan.

## Workflow follow-up

- Re-run 3.1 just before asking for the plan's approval.
- After the merge, comment on #579 with the PR and the archived change.
