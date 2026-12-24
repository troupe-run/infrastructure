# Design

## Context

See proposal.md, "Why". `ci-apply` holds 37 requirements. They fall into four groups by subject, with few citations
between them:

| Group | Requirements | Bytes (blocks) |
| --- | --- | --- |
| Plan and apply main (stays in `ci-apply`) | 14 | about 18,400 |
| What CI tests and when | 12 | about 15,700 |
| Which route a pull request's plan takes | 7 | about 9,100 |
| The drift job | 4 | about 5,300 |

The size gate already notes every reviewed file over `warn_above` (32,768 bytes), specs included (`quality-gates.toml`,
`[size]`). So a spec approaching `block_above` is already reported, and this change adds no new check.

The precedent is read-command-flag-values (#601). It moved two requirements from `development-workflow` to a new
`guard-commands` with a REMOVED delta ("Moved, word for word") and an ADDED one.

## Goals / Non-Goals

**Goals:**

- Every capability is well under `block_above`, without a `[size.allow]` entry, and each requirement's text is
  byte-for-byte what it was.
- Every citation of a moved requirement names the capability it now lives in.
- The next spec to fill up is split, not given a ceiling, without anyone having to remember the rule.

**Non-Goals:**

- Splitting `dependency-updates` (48,709 bytes, #665), `auto-merge` (42,259) or `mutation-testing` (42,612).
  Splitting `pr-review` or `development-workflow`, which are under ceilings with issues of their own.
- Rewording, merging or reordering any requirement.

## Decisions

### D1. Four capabilities, cut by subject (coordinator for the owner, 2026-12-24)

- `ci-apply` keeps how a declared change reaches the org. That covers the plan on every pull request, the apply on
  main and its approval, the environments, the state commit, scheduled and manual plans of main, merges waiting for
  the plan, and how a plan is shown (cut when long, files by hash).
- `ci-checks` takes "CI tests each version of the code once", "A change runs the checks its paths need", "The
  guard's tests run on every OS only when what they test changes", the four merge-queue requirements, "A draft pull
  request isn't tested or planned until it's ready", the check's workers, lint, tflint, coverage and audit gates, and
  the delivery preview check.
- `pr-plan-routes` takes "A pull request's run gets a credential only through main's pull request plan workflow",
  "A Python tooling dependency update isn't planned", "A Dependabot pull request isn't planned", and the member route
  and owner's-route requirements.
- `oob-drift` takes "What OpenTofu can't manage is checked whenever main is planned", "The drift job fails on a
  difference or an unreadable check, and says what it checked", "The event policy that allows the pull request plan
  is checked for drift" and "The drift job reads the Actions policies with a token of its own".

Some requirements could sit in two homes. Each goes where its first sentence's subject is:

- "A pull request's plan isn't run again in the merge queue" is about what the queue runs, so it's in `ci-checks`.
- "A draft pull request isn't tested or planned" is about readiness, so it's in `ci-checks`.
- The event-policy check is a drift check, so it's in `oob-drift`, though the policy serves the pull request plan.

Alternatives: three capabilities (routes left in `ci-apply`, about 28 KB) or two (only `ci-checks` split off, leaving
`ci-apply` over `warn_above`). Both leave `ci-apply` the default home for anything about CI, the pattern that filled
it.

### D2. Deltas are generated from the main spec, not retyped

The REMOVED and ADDED deltas are cut by a script from `openspec/specs/ci-apply/spec.md` at the requirement headers.
So each ADDED block is the main spec's bytes. Verification syncs a copy of `openspec/` and compares the result: the
union of the four capabilities' requirement blocks, keyed by header, is identical to the 37 blocks before the split.
Each new Purpose names the neighbouring capabilities, so a reader of one can find the rest.

### D3. Which citations change

A citation changes only when it names a moved requirement as `ci-apply`'s:

- "spec: ci-apply" on code or text about a moved requirement becomes the new capability. For example,
  `scripts/plan_route.py` becomes `pr-plan-routes`, `scripts/oob.py`'s Actions-policy check becomes `oob-drift`, and
  `scripts/queue_passed.py` becomes `ci-checks`. One that cites both kinds names both.
- "ci-apply design Dn" or "ci-apply D8" names the archived `ci-apply` change's design. That is a dated record, and it
  stays.
- "spec: ci-apply" on a requirement that stays in `ci-apply` (the state commit, environments, plan display, plans of
  main) stays. Every citation under `tofu/` is of this kind or the one above, so no `.tf` file changes, and the pull
  request plans nothing.

Another spec's requirement that cites a moved one changes by a MODIFIED delta that swaps only the capability's name
(`claude-plugins`, `org-settings`, `teams-and-access`). `ci-paths` names one in its Purpose, which is edited in place.
So is `ci-apply`'s own Purpose.

### D4. The working rule goes in openspec/config.yaml's context

It goes under "Working:", where every proposal reads it. A new requirement goes in the capability its subject belongs
to. When it would take that spec past the size gate's `block_above`, the change splits the spec along its seams, or
files a split issue and waits for it. It never adds a `[size.allow]` ceiling. This writes down the owner's standing
direction (2026-12-13, 2026-12-23: split, don't raise). Alternative: a stricter gate at 90% of `block_above` for specs.
Not taken, since `warn_above` already reports specs from 32 KiB (coordinator, 2026-12-24).

## Risks / Trade-offs

- [A change in flight modifies a moved requirement under `ci-apply`] → Its MODIFIED header no longer matches, and its
  archive fails loudly rather than silently. It retargets the delta to the new capability. None of the other open
  worktrees' changes touches a moved requirement today.
- [A citation missed] → Verification greps for every remaining "ci-apply" outside archived changes and classifies
  each as a design citation or a citation of a requirement that stays.

## Migration Plan

Merge. The archive creates the three specs and removes the moved requirements from `ci-apply`. There's no apply or
delivery. Rollback is a revert.
