# Proposal

## Why

The first drift run on `main` after `plan-pr-members` merged ([run 47626789260](https://github.com/troupe-run/infrastructure/actions/runs/47626789260),
2026-12-06) failed its new `actions policies` check with a 403: the drift job's read-only token (`administration:
read`) can't read infrastructure's Actions policies. GitHub's docs list Administration **write** for that read. Until
the job can read it, every drift run on `main` fails, so real drift is hidden behind a known failure. #509 records the
owner's choice of option (a) from `plan-pr-members` design D6 (owner, 2026-12-06).

## What Changes

- The drift job mints a second token from the same App key: infrastructure only, `administration: write`, nothing
  else. Only the drift check's Actions-policy reads use it. Every other check keeps the read-only token.
- `scripts/oob.py` takes that token from its own environment variable and uses it for the policy reads and nothing
  else. A hand run without it reads the policies with the owner's `gh` login, as today. A CI run (`--ci`) without it,
  or a run where it's set but empty, refuses before reading anything, naming the variable.
- Tests hold the drift job to reads: the workflow's second token has exactly that one permission on that one
  repository, and reaches only the drift check's step, under that variable; no other step calls GitHub; and the drift
  check sends the policy token only the policy reads, each a GET.
- The README, `oob/README.md` and the `ci-apply` spec say which token reads what, and why one token that could write
  exists in a read-only job.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ci-apply`: the drift job's credential requirement ("a token that can only read") changes. One more token, scoped to
  infrastructure with Administration write, reads the Actions policies, and only reads are sent with it.

## Impact

- `.github/workflows/tofu.yml` (the `oob` job: a second `create-github-app-token` step and one more env variable on
  the `oob.py` step).
- `scripts/oob.py` (where each check's reads go), `scripts/tests/test_oob_job.py`,
  `scripts/tests/test_oob_actions_policies.py`, `scripts/tests/test_oob.py`.
- `README.md`, `oob/README.md`, `openspec/specs/ci-apply/spec.md` (by the archive).
- No OpenTofu change, nothing applied to the org, and no delivered guard file: the App already holds Administration
  write on infrastructure (the apply uses it), so no App setting changes. The job runs only on `main` in `plan-main`,
  so only the first drift run on `main` after the merge proves the token reads the policies.
