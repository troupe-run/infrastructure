# Design

## Context

See proposal.md for why. What the route rests on, checked 2026-12-14:

- troupe's `ci.yml` runs on `pull_request` (`opened`, `synchronize`, `reopened`, `ready_for_review`), `merge_group`
  and pushes to `main`. A draft runs no legs (spec: ci-apply). There's no `workflow_dispatch`.
- troupe-run/troupe#782 (`probe-queue-flakes`, opened by the owner, closed unmerged 2026-12-13) had its own OpenSpec
  change of that name, so its commits passed `commit-branch-change`. Its `guard` check failed on `pr-closes-issue`,
  as expected for a description that closes nothing. Its Windows legs ran and failed, which was the point.
- The guard refuses an agent's `gh pr create` whose description closes no issue (`pr-closes-issue`), and allows an
  agent's `gh pr ready`, `gh pr close` and `git push origin --delete <branch>`.
- `.github/` is on the auto-merge protected list (docs/pull-requests.md, "Auto-merge").

## Goals / Non-Goals

**Goals:**
- A session that meets a platform-only failure can read, in the workflow docs, that a probe pull request is allowed,
  what it must look like, and who does each step.

**Non-Goals:**
- Changing the guard. Every step is already allowed, or refused in the way the section says.
- Making probes mergeable, or letting them skip any check but the review-before-ready step.

## Decisions

**D1. A section in `docs/pull-requests.md`, with a pointer from the ready rule.** A probe is a pull request from
open to close, which is that file's subject, and the requirement goes in the pull-requests spec beside it. The first
draft put both in development-workflow, but `uv run scripts/check.py`'s size gate refused it: the doc would grow from
84,449 to 87,715 bytes, over its 84,992 ceiling, and the spec (102,458) would pass its 103,424 one on archive. Both
ceilings were lowered when pull-request material moved out of them (#503, #553), so this follows that split rather
than raising them. The ready-once-clean paragraph in development-workflow's "Claude's review" links to the section,
so a reader of the rule finds its exception.

**D2. Probe pull request rather than a `workflow_dispatch` repeat job.** The issue asked whether a dispatchable job
would be better. `gh workflow run` is allowed by the guard (a permission prompt still asks), but troupe's CI has no
`workflow_dispatch` trigger, and adding one changes `.github/`, a protected path, for every future run. A probe needs
no change to CI: it runs the same legs a real pull request runs, which is what reproduces a CI-only failure.

**D3. The probe has its own OpenSpec change, never archived.** `commit-branch-change` accepts a commit only on a branch
with a matching change, so a `probe-<topic>` branch carries a `probe-<topic>` change whose proposal says it's a probe
and which change and issues it serves. It may be built on the served change's commits, so one run shows the old and
the new behaviour (as #782 did). The change goes with the branch; it never reaches `main`.

**D4. Its `guard` check is red, on purpose.** A probe closes no issue, so `pr-closes-issue` fails the `guard` check.
That's the second lock, after the owner not queueing it: a required check is red, so it can't merge, and auto-merge
can't qualify it.

**D5. The agent closes the probe and deletes its branch, and nothing else** (owner, 2026-12-14). Only for a probe
the owner opened, once its results are read, the agent runs `gh pr close <n>` and `git push origin --delete
probe-<topic>`; the guard already allows both. Every other pull request's close and branch's delete stays the
owner's. Alternative: the owner closes every probe, which leaves a finished probe open until they get to it.

## Risks / Trade-offs

- [A probe is used for work that should be a real pull request] → the section limits it to reproducing a failure CI
  can show and a local machine can't, and its red `guard` check stops a merge.
- [A probe left open] → the section ends it once the run is read; the closing step is named.
- [Each probe costs a Claude review and a full set of legs] → the same as one push to a real pull request; accepted.
