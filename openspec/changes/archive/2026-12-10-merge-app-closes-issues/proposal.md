# Proposal

## Why

A pull request that auto-merge queues doesn't close the issues its `Closes #n` names, so every worker closes them by
hand after the merge (#550). The merge queue merges as the account that queued the pull request, and GitHub closes a
linked issue only when that account can close it. The `troupe-run-merge` App has "Issues: read". Every pull request it
queued since auto-merge went on (troupe#663, #721, #725, #726, #732; website#176, #178, #194, #206, #210, #212) left
its issue open. Every one the owner queued closed it (the finding:
https://github.com/troupe-run/infrastructure/issues/550#issuecomment-7579149366).

## What Changes

- **The merge App gets "Issues: read and write"** (owner decision, 2026-12-10, option A). Its declaration in
  `oob/app-installations.json` and the token `auto-merge.yml` mints change from `issues: read` to `issues: write`.
  Nothing else changes: no other permission, no repository, and no code in `scripts/auto_merge.py`. The evaluator
  doesn't write issues itself; GitHub closes them on the queue's merge.
- **The merge-credentials spec says why the App needs it.** Its narrow-App requirement now names closing the issues a
  queued pull request closes, and a new requirement says a pull request it queued closes them.
- **The owner changes the App on GitHub before the merge.** The new token would be refused while the installation
  still has "Issues: read", so the App's permission is changed and accepted first (design D2). Then a pull request
  auto-merge queues shows its issue closed by that pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `merge-credentials`: "The merge App is narrow" lists closing issues among what the App needs. An added requirement
  says a pull request the App queued closes the issues it names when the queue merges it.

## Impact

- `oob/app-installations.json`: `troupe-run-merge`'s `issues` goes from `read` to `write`.
- `.github/workflows/auto-merge.yml`: `permission-issues: write`, and its comment says why.
- `scripts/tests/test_auto_merge_workflow.py`: the declared permissions it pins.
- `oob/README.md` ("The merge App (set up by hand)"): the creation steps and what its token can do.
- `docs/pull-requests.md` (Auto-merge): a queued pull request closes its issues.
- No OpenTofu resource and no delivered file changes, so no target in `guard_targets` is affected.
- On GitHub, by the owner: the App's Issues permission, then accepting it on the org's installation.
