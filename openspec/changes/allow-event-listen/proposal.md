# Proposal

## Why

Workers and the orchestrator wait on pull requests by polling: `gh pr view`, `gh pr checks` and `gh run list`, over and
over. `gh` 2.106 has `gh event listen --resource <pull request URL> --event <types>`, which waits for the next matching
event, prints it and exits, and `gh` now suggests it whenever an agent reads a pull request it's waiting on. The guard
refuses it, because `event` isn't on its `gh` allow-list (#477):

```
guard: gh-allow-list: gh event listen isn't on the guard's gh allow-list.
```

The owner decided on 2026-12-05 that listening is safe to allow: it changes nothing in any repository.

## What Changes

- **`gh event listen` joins the allow-list as a read**, with any flags: `--timeout`, `--count`, `--follow`,
  `--subscription`, `--jq` and `--template` included. Like the other reads, the hook grants it, so it runs without a
  prompt.
- **`gh event subscription` stays refused.** Its `create` and `delete` manage the account's subscriptions directly,
  and nobody asked for its `list` or `view`. Only `listen` is added.
- **`gh event --help` goes ahead as a help request.** `event` joins the list of `gh`'s own command groups, which was
  taken from `gh` 2.102.0, before `event` existed.
- **`docs/development-workflow.md` says so**, in the `gh-allow-list` row and in "What the guard grants".
- **Delivered to troupe and website** in the usual way, once CI is green on all three OSes and the owner approves the
  plan.

One thing to know: `gh event listen` isn't free of state. It creates an event subscription on the account for that pull
request and those event types, or reuses one. A subscription expires after 24 hours, and an account can hold only a
limited number at once (`gh help event listen`). It writes nothing to a repository, issue or pull request. Asked about
this, the owner confirmed on 2026-12-05 (relayed by the orchestrating session) that the decision covers it:
subscriptions live on the account, expire on their own and touch no repository, issue or pull request. So
`gh event listen` is allowed with any flags, and `gh event subscription` stays refused.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `development-workflow`: "Agents' gh commands are allow-listed" gains a scenario: waiting for a pull request's events
  with `gh event listen`, with or without `--timeout`, is allowed, and managing subscriptions isn't.

## Impact

- `scripts/guard.py` (`GH_READS`, `GH_BUILTIN_GROUPS`), `scripts/tests/test_guard_gh.py`,
  `scripts/tests/test_guard_grants.py`.
- `docs/development-workflow.md`.
- The delivered `scripts/guard.py` in troupe-run/troupe and troupe-run/website (an apply after the merge). Their
  sessions can listen only once that apply has run.
