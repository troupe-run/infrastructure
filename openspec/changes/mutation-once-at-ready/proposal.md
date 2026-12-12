# Proposal

## Why

`mutation-pr.yml` mutates a pull request's changes on `opened`, `synchronize`, `reopened` and `ready_for_review`,
within a 45-minute budget. A large pull request now takes about 46 minutes a job, on every push (troupe, 5–12 Dec:
median 30–46 minutes). Our pull requests get several pushes after they're marked ready (review fixes, rebases, guard
fixes): troupe#755 spent more than two hours mutating in one afternoon, and most of its reports were replaced before
anyone read them (#553). The owner decided (2026-12-12) to mutate a pull request's changes once, when it's marked
ready.

## What Changes

- **One run, when the pull request is ready.** The mutation runs on `ready_for_review`, and on `opened` when the pull
  request isn't a draft. A later push, or a reopen, doesn't start one.
- **The report names the head it measured.** The comment and the run's summary give the pull request's head commit
  the run mutated (the second parent of the merge it checked out). The report the mutate job hands on carries it,
  in its closed schema.
- **A report that's no longer current says so.** On each later push (and on a reopen), a cheap job edits the comment:
  it says which head the report measured, what the head is now, that later pushes weren't mutated, and how to ask for
  a fresh run. It runs no pull request code: it checks out the base commit only, like the comment job. Its summary
  says the push wasn't mutated. If the head goes back to the measured one, the notice is taken out. The comment job
  checks the head as it writes, so a push during a run is noticed too.
- **A fresh run on purpose: the `mutate` label.** Adding it to a pull request mutates its current head, through the
  same `pull_request` event and the same jobs, and the run takes the label off so it can be added again. It's
  declared with the workflow's labels, so every managed repository has it (design D3 says why a label, not a re-run
  or `workflow_dispatch`).
- **Unchanged:** the permission split (mutate: contents read and no secret; comment: base checkout only, pull requests
  write), drafts run nothing, unlisted repositories mutate nothing, and it's a report, never a required check.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mutation-testing`: "Each ready pull request's changed code is mutation tested, as a report" runs once at ready
  instead of on every push. Added requirements: the report names the head it measured and says when later pushes
  weren't mutated; the `mutate` label asks for a fresh run.
- `labels`: an added requirement declares `mutate` with the workflow's labels, in every managed repository.

## Impact

- `.github/workflows/mutation-pr.yml`: its triggers, concurrency, header comment, a job that takes the label off, and
  a job that marks the comment on later pushes. Delivered with the guard's files to the repositories
  `scripts/mutation.json` lists (troupe today), and its copy changes in each listed target of `guard_targets`
  (troupe, website, claude-plugins; only troupe is listed, so only troupe's copy changes).
- `scripts/mutation_pr.py` (delivered the same way): the report's `head` (version 2), the comment's head line and
  stale notice, a `mark` command, and `--current` on `comment`.
- `scripts/tests/test_mutation_pr.py`, `scripts/tests/test_mutation_workflows.py`, and a new `scripts/tests/test_mutation_pr_workflow.py`.
- `tofu/labels/workflow.json`: `mutate`, created in every managed repository (troupe, infrastructure, website,
  claude-plugins, .github) by the plan.
- `docs/development-workflow.md`'s "Mutation testing" section moves to a new `docs/mutation-testing.md` (owner,
  2026-12-12: the updated paragraph took the file past its size ceiling; part of #354), and its `[size.allow]`
  ceiling in `quality-gates.toml` comes down. Links in `README.md` and `docs/pull-requests.md` follow, and
  `README.md`'s row for the report says what changed.
- The plan: one label created per managed repository, and the delivered `mutation-pr.yml` and `mutation_pr.py`
  updated in troupe.
