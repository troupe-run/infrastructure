# Design

## Context

See proposal.md. `scripts/tests/test_auto_merge_workflow.py` compares the token step's `permission-*` inputs with the
merge App's permissions in `oob/app-installations.json`. #428 added `actions_variables` to a skip list and dropped the
input; this change undoes both.

## Goals / Non-Goals

**Goals:** the token reads `AUTO_MERGE` again; dropping the input again fails a test, not a live run.

**Non-Goals:** the switch values (stay `on`); the action's version; silencing the runner's warning.

## Decisions

- **D1: Restore the input, keep the warning.** The runner warns because `action.yml` doesn't declare the input; the
  action still reads it from `INPUT_PERMISSION-ACTIONS-VARIABLES` (`lib/get-permissions-from-inputs.js` at 64ab729).
  Alternatives: omit every permission input (the token would then inherit all the App's permissions, which loses the
  explicit list #238 asks for), or a different action (more change than the fix needs).
- **D2: The test names the reason.** The skip list goes back to `metadata` only, and the test's comment records that an
  "Unexpected input" warning doesn't mean the input is ignored, so the next reader doesn't repeat #363.

## Risks / Trade-offs

- [A later action version stops reading undeclared inputs] → the run reports `error` and queues nothing, as now; the
  test can't see it, the first run does.

## Migration Plan

Merge; the next `auto-merge.yml` run's summary shows `(on)` for the three repositories with verdicts, not `error`.
Rollback: none needed; an erroring run queues nothing.
