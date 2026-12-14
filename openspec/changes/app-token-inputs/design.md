# Design

## Context

See proposal.md, "Why". The pinned action is `actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc`
(v3.4.0, the latest release on 2026-12-14). Read at that commit:

- `action.yml` declares `client-id`, `app-id` (deprecated: "Use 'client-id' instead."), `private-key`, `owner`,
  `repositories`, `enterprise`, `skip-token-revoke`, `github-api-url` and a generated list of `permission-*` inputs.
  The list has neither `permission-issue-types` nor `permission-actions-variables`.
- `main.js` takes `client-id || app-id`, so the client ID alone names the App.
- `lib/get-permissions-from-inputs.js` builds the permissions from every environment variable that starts with
  `INPUT_PERMISSION-`, declared or not.

The runner checks only a step's `with:` keys against `action.yml`, and it turns each `with:` key into
`INPUT_<KEY>` uppercased, keeping hyphens. A step's `env:` is set on the same process.

The App's client ID was read from GitHub: `gh api apps/troupe-run-infrastructure` returns
`{"id": 5272634, "client_id": "Iv23li53vCSupVT4fpP6"}`.

## Goals / Non-Goals

**Goals:**

- No "Unexpected input" or "deprecated" annotation from any token step in this repository, with every token granted
  exactly what it's granted today.
- A test that catches the next undeclared or deprecated input, and the next pin bump, before a run does.

**Non-Goals:**

- Changing any token's permissions or repositories.
- The other repositories' workflows. troupe, website and claude-plugins already use `client-id` and declared inputs
  only (each default branch read on 2026-12-14). The delivered copies of claude-review.yml and
  dependabot-dispatch.yml are written here and use `client-id` already, so the new test covers them at the source.

## Decisions

### D1: Name the infrastructure App by its client ID, written in the workflow

`client-id: Iv23li53vCSupVT4fpP6` replaces `app-id: 5272634` in all seven steps. It's written out rather than read
from a variable, as `app-id` was and as claude-review.yml's client ID is. The client ID isn't secret, and a
literal in the file is what tofu-pr-plan.yml's `pull_request_target` run and the drift job see, with no variable to
declare in OpenTofu. The new test keeps the value in one constant that the drift, milestone-review and new tests
share.

*Alternative:* a `vars.INFRASTRUCTURE_APP_CLIENT_ID` set by OpenTofu. Rejected: it adds an OpenTofu resource and a plan
to hold a public constant that never changes.

### D2: Pass an undeclared permission as the step's `INPUT_PERMISSION-*` environment variable (owner's choice pending: recommended)

`permission-issue-types: read` (drift job) and `permission-actions-variables: read` (auto-merge's evaluator) move
from `with:` to the step's `env:` as `INPUT_PERMISSION-ISSUE-TYPES: read` and `INPUT_PERMISSION-ACTIONS-VARIABLES:
read`. The action reads the same variable either way, so the token is unchanged. The runner checks only `with:`, so
the warning goes.

The probe on `troupe-run/infra-probe-app-token-inputs` (run 49222756556, 2026-12-14) showed it:

- `app-id` plus `with: permission-issue-types` gave both warnings.
- `client-id` plus `env: INPUT_PERMISSION-ISSUE-TYPES` gave neither. The only annotation was the dummy key's
  failure.
- A node action given that `env:` and a declared `with: permission-issues` saw all three `INPUT_PERMISSION-*`
  variables, which is what `get-permissions-from-inputs.js` reads.

*Alternative B:* keep both under `with:` and record why. The warning stays on every run. That's what #429 did for
Variables, and #556 is the cost.

*Alternative C:* drop the explicit permission lists so the token inherits all the App's permissions. Rejected: the
drift token's read-only design (run-oob-check-daily D2) and the merge token's scope depend on the lists.

Both B and D2 rely on the action reading every `INPUT_PERMISSION-*` variable. A version that stops doing so would
break both equally. The pin test (D3) makes a bump read the new `action.yml`.

### D3: One test holds every token step to the pinned action's inputs

`scripts/tests/test_app_token_inputs.py` reads every workflow under `.github/workflows/`, finds each
`actions/create-github-app-token` step, and fails when:

- the step pins a commit other than `PINNED`, the SHA the declared list was read from;
- it gives `app-id`;
- it gives a `with:` key outside the declared list. The message names the `INPUT_PERMISSION-*` variable to use
  instead when the key is a permission.

The declared list is kept in the test, copied from the pinned `action.yml`, because tests run offline. The pin check
is what keeps the copy honest. Dependabot bumps the action, so its pull request fails here until someone reads the new
`action.yml`.

The existing per-workflow tests (drift job, milestone review, auto-merge) read a token's permissions from `with:`
today. They are changed to read them from both `with:` and the `INPUT_PERMISSION-*` environment, as the action
does, so each still fails when a permission is dropped.

## Risks / Trade-offs

- [An action version that ignores undeclared `INPUT_PERMISSION-*` variables] → The drift check's issue-types read
  and the evaluator's `AUTO_MERGE` read would 403 and fail loudly, as #429 did. The pin test makes a bump read the
  new `action.yml` first.
- [This pull request's runs can't show the warnings gone: tofu-pr-plan.yml runs as on main, and the drift and
  auto-merge jobs run only on main] → The probe shows the runner's behaviour before the merge. The first drift run
  and auto-merge run on main after the merge are checked for annotations, and the result is recorded on #556.

## Migration Plan

Merge, then read the annotations of the next `tofu.yml` run on main (the drift job and the plan's token steps), the
next `auto-merge.yml` run, and the next pull request's `tofu-pr-plan.yml` run. Rollback is a revert: no state or
OpenTofu resource changes, and the plan shows no changes.
