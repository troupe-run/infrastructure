# Tasks

## 1. The split

- [x] 1.1 Generate the deltas from `openspec/specs/ci-apply/spec.md` at its requirement headers (design D2). That's
  REMOVED for the 23 moved requirements, and ADDED, with a Purpose, for each of `ci-checks`, `pr-plan-routes` and
  `oob-drift`. Add the MODIFIED deltas for `claude-plugins`, `org-settings` and `teams-and-access`, whose only
  change is the cited capability. Verify `openspec validate split-ci-apply --strict` passes.
- [x] 1.2 Narrow `ci-apply`'s Purpose to what it keeps, naming the three new capabilities. Make `ci-paths`'s Purpose
  name "A change runs the checks its paths need" as `ci-checks`'s. Edit both in place, since neither is a delta.
  Verify both still pass `openspec validate <capability> --type spec --strict` (done 2026-12-24: both valid).
- [x] 1.3 Verify the move is word for word: archive a copy of `openspec/` and parse each requirement block, keyed by
  header. Check that the union over `ci-apply`, `ci-checks`, `pr-plan-routes` and `oob-drift` is byte-identical to
  `ci-apply`'s 37 blocks before the split, and that nothing is duplicated or missing. Check that each of the four
  specs is under 32,768 bytes, and that `openspec validate --specs --strict` passes on the copy. Done 2026-12-24:
  37 blocks before and after, none differing, missing or duplicated. `claude-plugins`, `org-settings` and
  `teams-and-access` equal main's with only the cited name swapped. The four specs are 18,821, 16,046, 9,477 and
  5,576 bytes, and `openspec validate --specs --strict` passes (41 passed).

## 2. Citations

- [x] 2.1 Point each citation of a moved requirement at its new capability (design D3). That covers the comments and
  docstrings in:
  - `ci-checks`: `.github/workflows/ci.yml` (paths, coverage leg, tflint, delivery preview), `.tflint.hcl`,
    `scripts/guard_tests_needed.py`, `scripts/queue_passed.py`, `docs/commit-checks.md`,
    `docs/development-workflow.md` (drafts), `docs/pull-requests.md` (drafts), `scripts/tests/test_ci_workflow.py`,
    `test_delivery_preview_workflow.py`, `test_needs_guard_tests.py`, `test_queue_passed.py` and
    `test_tofu_merge_group.py`.
  - `pr-plan-routes`: `scripts/plan_route.py`, `.github/workflows/tofu-pr-plan.yml`'s header (beside `ci-apply`,
    since it also plans), `docs/development-workflow.md` (Dependabot), `scripts/tests/test_plan_route.py` and
    `test_tofu_pr_plan_workflow.py`.
  - `oob-drift`: `.github/workflows/tofu.yml`'s oob job, `scripts/oob.py`'s Actions-policy check,
    `scripts/check-paths.toml`'s oob scope, `oob/README.md`, `scripts/tests/test_oob_actions_policies.py` and
    `test_oob_job.py`.

  Where a citation quotes a requirement's name, quote it as the spec has it. `test_ci_workflow.py`'s "One CI leg runs
  the coverage and audit gates" becomes "The check job runs the coverage and audit gates". Verify that
  `git grep -n ci-apply -- . ':!openspec/changes'` leaves only citations of requirements that stay, or of the
  archived change's design. List them in this task. Also verify that `git diff --stat origin/main -- tofu` is empty.

  Done 2026-12-24. Thirty citations moved; ruff passes on the rewrapped docstrings. What `git grep` leaves cites a
  requirement that stays: the plan on every pull request (`tofu-pr-plan.yml`'s header, beside `pr-plan-routes`;
  `plan_needed.py` and its test), the plan's display (`tofu-pr-plan.yml` lines 176 and 243, `plan_comment.py`,
  `test_plan_comment.py`, `test_plan_display_workflow.py`, `test_file_content_sensitive.py`, and the three `.tf`
  files' truncate-long-plans D7 notes), plans of main (`tofu.yml` lines 3, 21, 102 and 396, `main_ci.py`,
  `plan_target.py` and their tests), the state commit (`commit_state.py`, its test, `tofu/repositories.tf`,
  `tofu/modules/repository/main.tf`), the environments (`tofu/environments.tf`, `test_main_only_environments.py`)
  and the README's two workflows. The rest cite the archived design (`tofu.yml` line 466, `tofu/providers.tf`,
  `tofu/probe/main.tf`). The four spec lines (`ci-apply`'s title, and `claude-plugins`, `org-settings` and
  `teams-and-access`) change when the archive syncs. `git diff --stat origin/main -- tofu` is empty.

## 3. The working rule

- [x] 3.1 Add D4's rule to `openspec/config.yaml`'s "Working:" context, through the `openspec` skill. A new
  requirement goes in the capability its subject belongs to. A change that would take a spec past the size gate's
  `block_above` splits it along its seams, or files a split issue first, and never adds a `[size.allow]` ceiling.
  Verify `openspec instructions proposal --change split-ci-apply --json` shows it in `context`. Done 2026-12-24:
  it's there, after the 500-character rule.

## 4. Integration

- [x] 4.1 Run `uv run scripts/check.py` in full, with the orchestrator's slot, and verify it passes. Its size gate
  reports no spec over `block_above` without a ceiling. Done 2026-12-24: it passed on f372bd91's commit hook in
  218s (5,805 passed, 26 skipped), and the size gate found no added or grown file above 49,152 bytes.

## Workflow follow-up

- Open a draft pull request with a Conventional title and `Closes #654`, with the evidence from 1.3 and 2.1. It plans
  no change (nothing under `tofu/` is touched). Act on Claude's review of the last push, archive into the last
  implementation commit, run the openspec-scope check, then mark it ready.
- After the archive, verify `openspec validate --specs --strict` passes on the synced specs. Check that
  `openspec/specs/ci-apply/spec.md` holds 14 requirements and the three new specs hold 12, 7 and 4.
- After the merge, check #654 is closed and its roadmap card says Done.
