# Proposal

## Why

Every infrastructure pull request that touches what OpenTofu reads waits for the owner to approve the `plan-pr`
environment. The approval comes before the plan runs, so there is nothing to judge, and it comes back after every
push: on 2026-12-06 three pull requests needed seven approvals (#505). The owner decided (2026-12-06) that org members'
pull requests plan without an approval, non-members keep it, and the `apply` approval stays.

Doing that with a rule in `tofu.yml`, or with a second environment any branch can name, would hand the App's key to
any pushed branch: on `pull_request` the pull request's own workflow runs, agents push as the owner, and the guard
isn't a security boundary. A probe (troupe-run/infra-probe-prt-env) showed a safe way. The owner chose it (option B,
2026-12-06).

## What Changes

- The pull request's plan moves to a workflow of its own, `tofu-pr-plan.yml`, triggered by `pull_request_target`.
  GitHub runs `main`'s copy of it, so a pull request can't change how it routes or what it runs before routing.
- A job with no secrets routes each ready pull request to one of two environments:
  - `plan-pr-member` (new): no approval, **main-only**. Used when the author is an org member (`OWNER`/`MEMBER`), the
    head is in this repository, and, of what OpenTofu reads, it changes only data files under `tofu/` (`*.json`,
    `*.yml`), with no symlink (owner, 2026-12-06: option B).
  - `plan-pr` (as now): the owner approves each run. Used for a non-member's pull request from a branch here, and
    for any pull request that changes code: any `.tf` file, `.github/**`, `scripts/**`, the provider lock,
    OpenTofu JSON or `org-profile/`. Any OpenTofu code can read the credentials from the process environment, so a
    list of dangerous `.tf` text was rejected (design D3).
- A fork's pull request isn't planned, as today (owner, 2026-12-06).
- The member route plans with the lock read-only as well, so it can load only providers already locked on `main`.
- A repository Actions event policy allows `pull_request_target` for `tofu-pr-plan.yml` alone. GitHub blocks the
  event on public repositories by default. OpenTofu can't manage it: the owner creates it once with a `gh api` command,
  and `scripts/oob.py` checks it from `oob/actions-policies.json`.
- `plan-pr` becomes main-only too, since every pull request plan now runs from `main`.
- **BREAKING (process):** after the second step, `tofu.yml` no longer plans pull requests. The required check keeps its
  name, `plan (pull request)`, so the ruleset doesn't change.
- The two steps land in two pull requests, because a pull request's required plan comes from `main`'s workflow (design,
  Migration Plan).
- The docs say which pull requests wait for the owner and why: the development workflow, the README, `tofu.yml`,
  `environments.tf`, `oob/README.md` and the `ci-apply` spec.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `ci-apply`: a pull request's plan needs the owner's approval only for non-members and for changes to what runs with
  the secrets. It runs `main`'s workflow, and the approval-free credential is reachable only from `main`. The drafts,
  Dependabot and merge-queue requirements say "asks for an approval" only where it still does. An Actions event
  policy joins the drift check.

## Impact

- `.github/workflows/tofu-pr-plan.yml` (new), `.github/workflows/tofu.yml` (its `changes` and `pr-plan` jobs leave in
  the second step; the `merge_group` report of `plan (pull request)` stays).
- `scripts/plan_route.py` (new) with tests; `scripts/oob.py` with a new check, and `oob/actions-policies.json`.
- `tofu/environments.tf`: `plan-pr-member` added; `plan-pr` main-only in the second step. These are a plan the
  owner approves. No delivered file changes: `guard_targets` (troupe, website) get nothing.
- The owner, once: create the Actions event policy (the command is in the design), and keep their org membership
  public (done 2026-12-06), so `author_association` reads `MEMBER`.
- The infrastructure App's read token may need a permission to read Actions policies. The design says how that's
  checked.
