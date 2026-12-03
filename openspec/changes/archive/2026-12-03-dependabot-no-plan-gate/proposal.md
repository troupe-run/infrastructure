# Proposal: a Dependabot pull request isn't held for a plan approval

## Why

GitHub gives runs that Dependabot triggers no repository or environment secrets. So on a Dependabot pull request,
`plan (pull request)`'s first step finds no `TF_VAR_state_passphrase`, says "No secrets for this run", and skips every
later step. The `plan-pr` environment's approval comes first, though, so the owner is asked to approve a job that does
nothing. #433's run 46328315731 was approved, and only "Secrets available?" ran. Dependabot pull requests sit waiting
on that approval (#464).

Nothing is lost by skipping it: `plan (main)` after the merge still runs with the secrets, and the apply still needs
the owner's approval. Owner, 2026-12-03: "just do dependabot for now, it's a quick win". Whether other pull requests'
plans could run unapproved with read-only credentials is a later Decision, not this change.

## What Changes

- `tofu.yml`'s `changes` job, which already answers "no plan" for a draft, also answers "no plan" for a pull request
  whose author is `dependabot[bot]`, with a notice saying why. `pr-plan`'s existing condition then skips the job, so
  no approval is asked and the required check passes as skipped.
- The author is read from the pull request (`github.event.pull_request.user.login`), not from `github.actor`, which
  is whoever re-runs the workflow.
- Every other pull request is gated as before. If `changes` fails, the plan runs and asks for approval, as it does on
  any pull request.
- `docs/development-workflow.md` and the README say a Dependabot pull request isn't planned.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `ci-apply`: adds a requirement that a Dependabot pull request's plan is skipped without asking for approval.

## Impact

- `.github/workflows/tofu.yml`: one step in `changes`, and the conditions of its two other steps. The lines
  Dependabot's open pull requests #431 and #432 change (action pins) are left alone.
- `scripts/tests/`: a test of the rule, evaluated as GitHub evaluates it.
- `docs/development-workflow.md`, `README.md`.
- Nothing is applied to the org: no `tofu/` change, so this pull request's own plan is skipped.
