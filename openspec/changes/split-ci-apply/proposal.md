# Proposal

## Why

`openspec/specs/ci-apply/spec.md` is 48,747 bytes against the size gate's 49,152-byte limit for spec files, so its
next requirement of any size won't fit (#654; found by #595, whose requirement went into `guard-delivery` instead).
The standing rule is to split such a file, not raise a ceiling. Nothing written down says so, though, or where a new
requirement goes when its likeliest home is full. `dependency-updates` (48,709 bytes) is the next spec to hit it
(#665).

## What Changes

- `ci-apply` is split along its own seams into four capabilities. Each requirement moves word for word, its
  scenarios included; only its home changes. Nothing is added to `[size.allow]`:
  - `ci-apply` keeps how a plan reaches the org (about 19 KB, 14 requirements).
  - `ci-checks` takes what CI tests and when (about 16 KB, 12 requirements).
  - `pr-plan-routes` takes whose approval a pull request's plan waits for, and which pull requests aren't planned
    (about 10 KB, 7 requirements).
  - `oob-drift` takes the drift job, which checks what OpenTofu can't manage (about 6 KB, 4 requirements).
- `ci-apply`'s Purpose is narrowed to what it keeps, and names the three new capabilities.
- Every citation of a moved requirement as "spec: ci-apply" names its new capability instead: in scripts, tests,
  workflows, docs, the README and other specs' text. A citation of the archived `ci-apply` change's design
  ("ci-apply design D2") stays. So does a "spec: ci-apply" citation of a requirement that stays.
- `openspec/config.yaml` gains a working rule: a new requirement goes in the capability its subject belongs to. A
  change that would take a spec past the size gate's `block_above` splits that spec along its seams, in that change
  or after a split issue filed first. It never adds a `[size.allow]` ceiling.

## Capabilities

### New Capabilities

- `ci-checks`: what CI tests and when. That's the check's legs and gates, paths, the guard's OS legs, the merge queue,
  draft pull requests and the delivery preview check. It holds ci-apply's requirements on those, word for word.
- `pr-plan-routes`: which route a pull request's plan takes. That covers the member route, the owner's approval and
  the pull requests that aren't planned, and the credential a pull request's run gets only through main's plan
  workflow. It holds ci-apply's requirements on those, word for word.
- `oob-drift`: the drift job. It checks what OpenTofu can't manage whenever main is planned, says what it checked,
  and reads the Actions policies with a token of its own. It holds ci-apply's requirements on those, word for word.

### Modified Capabilities

- `ci-apply`: the 23 requirements above are removed and moved, unchanged, to the three new capabilities. Its other
  14 requirements are untouched.
- `claude-plugins`: "The settings' sources plan only on the owner's route" cites the member route as
  `pr-plan-routes` instead of `ci-apply`. No other word changes.
- `org-settings`: "Issue types and the org project are checked for drift" cites the drift job's schedule as
  `oob-drift` instead of `ci-apply`. No other word changes.
- `teams-and-access`: "Each App's installation is declared and checked" does the same. No other word changes.

## Impact

- `openspec/specs/ci-apply/spec.md` (Purpose and the moved requirements), and the new `openspec/specs/ci-checks`,
  `pr-plan-routes` and `oob-drift` (created by the archive).
- The three requirements above. `ci-paths`'s Purpose, which names "A change runs the checks its paths need" as
  `ci-apply`'s, is edited in place to say `ci-checks`'s (a Purpose isn't a delta). `state-and-apply` cites a plan
  posted by CI, which stays in `ci-apply`.
- Spec citations in comments and docstrings under `scripts/`, `.github/workflows/`, `.tflint.hcl`, `oob/README.md`,
  `README.md`, `docs/development-workflow.md`, `docs/pull-requests.md` and `docs/commit-checks.md`. Nothing under
  `tofu/` changes: each of its citations is of a requirement that stays, or of the archived change's design. So the
  pull request plans no change.
- `openspec/config.yaml` (the new working rule). It isn't a delivered file, so no `guard_targets` repository is
  affected.
- No behaviour changes; no workflow, script or test logic changes.
