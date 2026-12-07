# Design

## Context

#517 lists three rules the live `worker` and `orchestrator` skills held and the docs didn't. The plugin skills in
troupe-run/claude-plugins state them today (worker `SKILL.md`: "To wait for a review…" and "The machine is shared…";
orchestrator `SKILL.md`, section 5: "A bypass merge skips the queue's run…"). The owner added a fourth on 2026-12-07,
after #521 and #527 each needed two plan approvals.

What's there now:
- README, "Ask for one plan approval", says to do everything that pushes before marking ready, but not what to do
  once the plan is approved, nor how to get a plan as evidence without pushing.
- `docs/pull-requests.md`, "Working on a pull request", has the full-check slot ("Agents working in parallel") but no
  bypass rule and nothing about waiting.
- `docs/development-workflow.md` names `gh event listen` as granted, but not the older-branch case. It's 1 byte under
  its `[size.allow]` ceiling on `main`.
- troupe's `contributing/working-on-a-pr.md`, "Waiting on GitHub", says to wait with `gh event listen` and to poll at
  60 to 90 seconds; its `contributing/flake-hunt.md` shows `--load 2` but no limits.

## Goals / Non-Goals

**Goals:** each rule stated once, in the doc a worker already reads for that step, so the plugin can link instead of
copy.

**Non-Goals:** changing the guard (it already refuses `gh event listen` on an older copy and allows polling);
changing the plugin skills (their own issue, after this merges); splitting `development-workflow.md` (#354).

## Decisions

### D1. `docs/pull-requests.md` for the pull-request rules, README for the plan rule

The bypass and waiting rules are about a pull request on its way to merge, which is what `pull-requests.md` covers,
and `development-workflow.md` can't grow. The no-push rule belongs beside "Ask for one plan approval" in README,
which already holds the plan-approval route; splitting it across two files would make two places to update. README is
44 KB, under the 48 KiB block limit, so a paragraph fits.

### D2. The flake-hunt limits go in troupe's `flake-hunt.md`

The tool, its options and its examples are troupe's; the limits are a property of how to run it on a shared machine.
Putting them here would make a troupe worker read an infrastructure doc to use a troupe script, and the numbers would
drift from the tool's own doc. So the limits go in troupe's doc, and this repository's slot paragraph links there in
one sentence. The troupe change is a small docs pull request from its own worktree (the orchestrator makes it), with
its own issue on the board.

### D3. The waiting rule names both repositories' commits

The guard here allowed `gh event listen` in 63161f75; troupe got it with the delivery cfffcde9. A worker reads the
commit for the repository it's in, so both are named. Checking whether a branch has it:
`git merge-base --is-ancestor <commit> HEAD`.

### D4. A must-fix after the approval

The owner's rule covers nits. A must-fix found after the approval still has to be fixed, which means a push and a
second approval. The docs say so, and that the worker tells the owner before pushing. Owner decision, 2026-12-07:
a must-fix after the approval is still fixed, and the worker tells the owner (through the orchestrator) before
pushing; late nits go to a follow-up issue, with no push.

## Risks / Trade-offs

- [The plugin keeps stating the rules until it's changed] → the pull request lists what each skill can drop, and a
  claude-plugins issue tracks it.
- [The troupe pull request merges later than this one] → the link from here names the doc, which exists already; only
  the limits are missing until then.
