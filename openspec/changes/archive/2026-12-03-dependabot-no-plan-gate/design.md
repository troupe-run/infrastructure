# Design

## Context

`tofu.yml` decides in its `changes` job (no environment, no secrets) whether a pull request needs a plan. On a draft,
its `draft` step answers `plan=false` with a notice; otherwise its `paths` step asks `scripts/plan_needed.py`.
`pr-plan` runs only when `changes` failed or answered `plan=true`; skipped, it asks for no approval and its required
check counts as passed. A Dependabot pull request's run holds no secrets, so `pr-plan` plans nothing even when
approved (proposal, Why).

## Goals / Non-Goals

**Goals:**
- No approval asked on a Dependabot pull request, through the same skip a draft uses.

**Non-Goals:**
- Planning any pull request without approval, with read-only credentials or otherwise (a later Decision).
- Other bots (release-please, the Apps): their pull requests stay gated.
- `pr-plan`'s "Secrets available?" step stays, for a fork's pull request and for a Dependabot one whose `changes`
  job failed.

## Decisions

### D1. A step in `changes`, not a clause in `pr-plan`'s condition

A `dependabot` step in `changes`, beside `draft`, answers `plan=false` with a notice; `changes`' `plan` output takes
the first answer of `draft`, `dependabot` and `paths`, in that order, and `paths` doesn't run on a Dependabot pull
request. `pr-plan`'s condition is unchanged.

The checkout and uv steps still run on a Dependabot pull request (a few seconds, no secrets): their `if:` lines sit
next to the `uses:` lines Dependabot's open pull requests change, and editing them would make those pull requests
conflict. For the same reason the new step goes last in the job.

Alternative: add `github.event.pull_request.user.login != 'dependabot[bot]'` to `pr-plan`'s `if:`. That would also
skip when `changes` fails, but it's a second mechanism for "this pull request needs no plan", and the job summary
would say nothing about why. One place answers that question, and the notice is shown in the run.

### D2. The pull request's author, not the run's actor

`github.event.pull_request.user.login == 'dependabot[bot]'`. `github.actor` is whoever triggered the run (a person
re-running it, or pushing to the branch), and `github.triggering_actor` likewise; the pull request's author doesn't
change. A login is GitHub's account name, which nobody else can take.

### D3. A failed `changes` job still plans

As for a draft (spec: "The draft check itself fails"), a failure of `changes` means `pr-plan` runs and asks for
approval. On a Dependabot pull request that's the old no-op approval: rare, and safe.

## Risks / Trade-offs

- [A person pushes a commit to a Dependabot branch, which then isn't planned] → In this repository a ruleset lets only
  Dependabot create or update `dependabot/` branches (spec: dependency-updates), and the `guard` check refuses a
  Dependabot branch whose commits change more than dependency files. Whatever lands, `plan (main)` plans it with the
  secrets and the apply waits for the owner, as before.
- [The skip loses a plan] → It doesn't: Dependabot's run never had the secrets to plan with.
- [Dependabot's open pull requests #431 and #432 change `tofu.yml`'s action pins] → this change edits only the
  `paths` step's `if:`, the job's `outputs` and comments, and adds a step at the end, away from the `uses:` lines
  (D1). Whichever lands second rebases cleanly.

## Migration Plan

None: a workflow change, live once merged. Evidence after the merge: `@dependabot rebase` on one of #431–#433, then
its run's `plan (pull request)` is skipped with no approval asked, and the required check is green.
