# Tasks

## 1. No pending skill links

- [ ] 1.1 Empty `SKILL_LINKS_PENDING` in `scripts/guard.py` and update its comment; change the test pinning its
  contents to pin it empty, add a test that a missing `.claude/skills/openspec` fails under the default set, and keep
  the pending-parameter test; `uv run pytest scripts/tests/test_guard_skill_links.py` passes.
- [ ] 1.2 Update the `skill-links` row in `docs/development-workflow.md` and step 4 of `docs/tool-versions.md` to say
  the set is empty and when a name may join it; the docs size gate passes.

## 2. The skills-scope rule

- [ ] 2.1 Write tests first (`scripts/tests/test_guard_skills_scope.py`), one per scenario of "OpenSpec keeps its
  skills in the repository", plus quoted values, a trailing comment, an indented `skillsScope` inside a block, and a
  run of the GitHub check on a head missing the setting; see them fail.
- [ ] 2.2 Add `SKILLS_SCOPE_RULE` to `RULES` and the `skills_scope` rule to the GitHub check in `scripts/guard.py`
  (design D2–D4); the tests from 2.1 pass, and `uv run scripts/check.py` passes.
- [ ] 2.3 Add the `skills-scope` row to the rules table in `docs/development-workflow.md`; the size gate passes.

## 3. Proof against the governed repositories

- [ ] 3.1 Run `skill_links` and `skills_scope` from this branch, with the default pending set, against `origin/main`
  of troupe, website and claude-plugins (fetched, read-only) and this repository's `main`; record each repository,
  SHA and result here. All pass (design D5).
- [ ] 3.2 Name the delivered files that change (only `scripts/guard.py`) in the pull request, and that the delivery
  lands on the three `main`s with no pull request once the owner approves the plan.

## Workflow follow-up

- Re-run 3.1 just before asking for the plan's approval.
- After the merge, comment on #579 with the PR and the archived change.
