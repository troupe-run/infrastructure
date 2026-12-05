# Proposal

Issue: #480.

## Why

Org and infrastructure knowledge has built up in agent session memories, which only the sessions that load them can
read. A review on 2026-12-05 checked about 60 of them against `origin/main` (0be1156) and grouped what's still true by
where it belongs. Moving it into the repository puts it in one place, where every session and the owner read the same
thing, and lets the memories be deleted. The owner also decided (2026-12-05) that local mutation runs are allowed
within limits, which the workflow doc currently forbids outright.

## What Changes

Documentation only. Each claim is re-checked against `origin/main` before it's written; anything no longer true is
left out.

- **CLAUDE.md**: corrects nine stale or missing points (auto-merge is on, #320; the worker's full-SHA lease push,
  #452; `gh event listen` is allowed, #477; sign-off is `git commit -s` only; a documented route after a guard
  refusal is allowed, #136, #217; the delivery condition includes the delivery preview; probe repositories are
  `infra-probe-*`, written out; long commits run in the background, #459; milestones close only by a pull request to
  `tofu/milestones.json`). Adds a short "Working here" section: ask open decisions directly, batch minor
  corrections, closing words close issues, check for a live writer. CLAUDE.md stays lean and points at the docs.
- **README.md**: plan and approval habits in "Running a plan" and "Changing the org" (fast-forward before a local
  plan, `op` timeouts, re-run only `main`'s head, late schedules, one plan approval, watching the `tofu` run, reading
  the plan while the apply waits); two reds after a merge that aren't drift; required checks and ruleset patterns in
  "How main is protected"; new sections "Provider and GitHub behaviour" and "Writing tests and workflows here".
- **docs/development-workflow.md**:
  - line 5 names the website among the governed repositories;
  - "Claude's review": a change to the review tests itself;
  - "Auto-merge": a pull request queued by hand is armed as rebase, never squash, and how to recover one armed as
    squash;
  - review fixes are folded or stacked by their Conventional Commit type;
  - sign-off on every commit where DCO is required, by `git commit -s`;
  - a re-run tests a stale merge commit;
  - the `guard-tamper` substring, an open pull request running its own branch's guard, probing a guard change on a
    troupe clone, probe tips, Dependabot's skipped release after a close, issue forms missing from `issueTemplates`;
  - agents working in parallel: one worktree per change, and troupe's single full-check slot;
  - **"Mutation testing"**: "Mutation runs happen only in CI. Never run them on your own machine" is replaced by the
    owner's decision (2026-12-05): a local run is allowed with the unit tests only, one module at a time, holding the
    full-check slot; a module that sends signals or manages processes runs in a container; never the full suite.
- **openspec/config.yaml**, "Working": name every guard target in a delivered-file change; keep requirements short and
  new rules in ADDED requirements; write only what stays true once a pending issue lands; check plan claims against
  the real provider.
- **oob/README.md**: a new "App tokens in workflows" section, the code security configuration's limits on our plan,
  and Pages, token-verify and registrar notes under troupe.run's DNS.

Out of scope:

- `org-profile/CONTRIBUTING.md`'s sentence exempting members' signed commits from the sign-off, which the merge queue
  contradicts (troupe #328). That's #483, a separate change.
- A "Known gaps" line that a re-run Dependabot pull request isn't auto-merged: #457, open, will fix it, so by the
  pending-issue rule this change adds to `openspec/config.yaml` it isn't written into a living doc.

- The orchestrator and worker skills, and deleting the memories (the orchestrator does that after the merge).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No requirement changes: the docs describe existing behaviour, and the mutation decision changes guidance for
agents, not anything a spec requires (the `mutation-testing` spec covers CI's runs only). `skip_specs: true`.

## Impact

- `CLAUDE.md`, `README.md`, `docs/development-workflow.md`, `oob/README.md`, `openspec/config.yaml`: prose only.
- No OpenTofu, workflow, script or delivered file changes, so no plan runs (`scripts/plan_needed.py`).
- Closes #480.
