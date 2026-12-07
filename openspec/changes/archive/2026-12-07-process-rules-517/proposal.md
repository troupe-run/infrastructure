# Proposal

## Why

The live `worker` and `orchestrator` skills hold process rules the workflow docs don't (#517, from #489). The plugin
copies in troupe-run/claude-plugins point to the docs for process rules, so until the docs have them the plugin has
to state them itself, and two copies drift. On 2026-12-07 the owner added a fourth: #521 and #527 each needed the
owner to approve a plan twice, because the worker pushed after the first approval.

## What Changes

- **Bypass-merge conditions.** A bypass merge skips the merge queue's run, so before the owner bypasses, the worker
  rebases onto `main`, runs the full check, and CI passes on that head. In `docs/pull-requests.md`, "Working on a pull
  request".
- **Waiting on an older guard.** Wait for a pull request's events with `gh event listen`, but the guard runs from the
  worktree's own `scripts/guard.py`, so a branch from before the change that allows it (here 63161f75; in troupe the
  delivery cfffcde9) refuses it. Poll there, every 60 to 90 seconds, and don't rebase only for this. In
  `docs/pull-requests.md`, "Working on a pull request".
- **Flake-hunt limits.** `scripts/flake_hunt.py` is troupe's tool, so its limits go in troupe's
  `contributing/flake-hunt.md` (design D2), through a troupe follow-up pull request: `--load` of 2, never more than 4,
  one hunt at a time, only while holding the full-check slot, and no hand-made load. Here, "Agents working in
  parallel" says so in one sentence and links to it.
- **No push after a plan is approved** (owner, 2026-12-07). In this repository, once the owner has approved a pull
  request's plan, the worker pushes nothing more. Before the plan reaches the owner it has archived, run the full
  check (the size gate included) and put every task's evidence in the branch. A task that needs a plan as evidence,
  when the local plan can't run, asks the owner to run `uv run scripts/tofu.py plan` in the worktree rather than
  pushing for CI's. A late review nit gets a thread reply and a follow-up issue on the board, not a push. In README,
  "Ask for one plan approval", which already asks for one approval but doesn't say what to do after it.
- `docs/development-workflow.md` doesn't change: it's at its size ceiling (#354 splits it).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pull-requests`: four new requirements, one per rule: when the owner may bypass the queue, how to wait on an older
  guard, where the flake-hunt limits are, and that nothing is pushed after a plan is approved here.

## Impact

- `docs/pull-requests.md` and `README.md` (prose only; both under the size gate's block limit).
- troupe: `contributing/flake-hunt.md`, by a separate pull request from its own worktree (tasks section 2).
- troupe-run/claude-plugins: once this merges, the `worker` and `orchestrator` skills can point to these sections
  instead of stating the rules. The pull request lists what each can drop; changing the plugin is its own issue.
- No code, guard or OpenTofu change, so no plan changes and nothing is delivered.
