# Tasks

Source wording: the 2026-12-05 memory reviews (infrastructure sections 4 and 5; orchestrator Target 4). Each claim is
re-checked against `origin/main` before it's written, and dropped if no longer true.

## 1. CLAUDE.md

- [x] 1.1 Update steps 4 and 6, step 7, the Commits line, the throwaway-repository and milestone sentences, the
  Guardrails "Follow its fix" bullet and the delivery paragraph; add a "Working here" section. Verify each claim
  against the doc it points to (dw "Auto-merge", `force-push` and `gh-allow-list` rows, "What a commit runs",
  "Throwaway repositories"; README "Delivering the guard"; CONTRIBUTING "Milestones"), and that every link resolves
  (`uv run scripts/check.py` passes)

## 2. README.md

- [x] 2.1 "Running a plan": fast-forward before a local plan, `op` prompts, re-run only `main`'s head, late schedules,
  and the two reds after a merge that aren't drift. Verify against `tofu.yml` (job `needs`) and `scripts/plan_target.py`
- [x] 2.2 "Changing the org": one plan approval, watching the `tofu` run, reading the plan while the apply waits, the
  declined read-only plan App; the milestones and milestones-notice layout rows. Verify against `tofu.yml` and
  `milestones-notice.yml`
- [x] 2.3 "How main is protected": a newly required check blocks open pull requests; ruleset patterns that match
  nothing. New sections "Provider and GitHub behaviour" and "Writing tests and workflows here". Verify the cited
  files and lines exist (`board_options.py` `GITHUB_ACTIONS`, `test_board_job.py`, `test_guard_nested.py`,
  `claude-review.yml`'s permission gate)

## 3. docs/development-workflow.md

- [x] 3.1 Line 5 names the website among the governed repositories (`guard_targets`)
- [x] 3.2 "Claude's review", "Auto-merge" and the merge gates: the review tests itself; queueing by hand arms rebase,
  and recovering one armed as squash; fold or stack review fixes; sign-off on every commit; a re-run tests a stale
  merge commit
- [x] 3.3 Rules table and guard sections: `guard-tamper` substring; an open pull request runs its own branch's guard;
  probing a guard change on a troupe clone; probe tips; Dependabot's skipped release; `issueTemplates`; agents in
  worktrees and troupe's full-check slot. Left out: a "Known gaps" line for #457, which is open and will fix it
  (config.yaml's pending-issue rule). Moved to README's "Writing tests and workflows here": the troupe-clone probe,
  so the doc stays under its `[size.allow]` ceiling (109,308 of 109,568 bytes)

- [x] 3.4 "Mutation testing": replace "Mutation runs happen only in CI" with the owner's decision (2026-12-05): unit
  tests only, one module, holding the full-check slot; signal or process code in a container; never the full suite.
  Verify `git grep -n "only in CI" docs` no longer finds the old line, and no doc still forbids every local run

## 4. openspec/config.yaml and oob/README.md

- [x] 4.1 config.yaml "Working": guard targets in proposals, requirement length and ADDED requirements, pending-issue
  wording, real-provider plan claims. Verify `openspec validate memory-sweep --strict` passes, so the config still
  parses
- [x] 4.2 oob/README.md: "App tokens in workflows", the code security configuration's limits, Pages, token-verify and
  registrar notes. Verify the cited lines (`tofu.yml`'s token step comment, `tofu/org.tf`) still say so

## 5. Integration

- [x] 5.1 Run `uv run scripts/check.py` and `openspec validate memory-sweep --strict`; verify both pass, and that
  `git diff origin/main --stat` lists only the five files above and this change
- [x] 5.2 Open a draft pull request with `Closes #480`, using `--body-file`, and act on Claude's review until the review
  of the last push leaves no must-fix or decision open
  Done: #484. The first review's one nit (stray blank lines) was fixed in bf49121; the review of bf49121 found nothing

## Workflow follow-up

- Archive on the branch, mark ready, the owner merges (or the merge App queues it).
- After the merge: check #480 is closed and its card says Done; the orchestrator deletes the promoted memories.
