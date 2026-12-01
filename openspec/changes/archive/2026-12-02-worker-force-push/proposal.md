# Proposal

## Why

Folding a review fix into the commit that introduced the code rewrites a pull request's branch, so it needs a
force-push. Today only the owner does those: on 2026-12-01, troupe#553 and #594 needed six owner-run force-pushes,
four of them only folds. The owner decided (2026-12-01, #452) to keep rebase merges and folding, and to let workers
force-push their own pull request's branch ("Only B"). Squash merges and a hidden `amend:` type were declined.

Nothing in this repository stops an agent's force-push today. The guard reads no `--force`, `-f`, `+ref` or lease,
in `claude-pre-tool-use` or `pre-push`. GitHub's "protect main" ruleset refuses a non-fast-forward push to the
default branch, for everyone. What actually stops a worker is auto mode's own check, and the worker and orchestrator
skills, which say force-pushes are the owner's. So the guard has to start telling a safe force-push from an unsafe
one, before it can grant the safe one.

## What Changes

- In a Claude Code session, the guard refuses every `git push` that can rewrite a remote branch: `-f`, `--force`,
  `--mirror`, a refspec starting with `+`, `--force-if-includes` without a lease, and any `--force-with-lease` other
  than the one shape below. Each refusal's fix prints the allowed command with the branch and SHA filled in.
- It allows exactly one shape: `git push --force-with-lease=<branch>:<full sha> origin <branch>` (or
  `origin HEAD:<branch>`), optionally with `--force-if-includes` and `-C <path>`, when all of these hold:
  - `<branch>` is the branch checked out where the push runs;
  - `origin` is this repository on GitHub, and it has an open pull request from `<branch>`, in the same repository;
  - `<branch>` isn't the default branch, and GitHub reports it as not protected (no ruleset or branch protection),
    which leaves out release-please's and Dependabot's branches;
  - `<sha>` is 40 hex digits and is the branch's tip on GitHub now.
- The bare `--force-with-lease` (no SHA), and `--force-with-lease=<branch>`, are refused. A bare lease checks against
  the remote-tracking ref, which any fetch can quietly bring up to date, so it doesn't prove the agent saw the tip it
  overwrites. The fix prints the command with the remote-tracking ref's SHA written out.
- A lease whose SHA isn't GitHub's tip is refused: someone pushed since. The fix says to fetch, look at what's new,
  and rebase onto it before leasing the new tip.
- When the guard can't read GitHub (no `gh`, no network, an error), the force-push is refused, saying why.
- The guard **grants** the allowed shape (answers "allow"), so it runs without auto mode's check, under the same
  conditions as a `gh` grant: a plain command through the Bash tool, and a guard identical to `origin/main`'s. A
  person's own `ask` and `deny` rules still apply.
- A deletable throwaway repository (`troupe-run/infra-probe-*`) is exempt, as for its other writes. A kept one
  (`spike-*`, `bakeoff-*`) isn't: it's kept as a record, and a force-push can lose part of it.
- An ordinary (fast-forward) push, and a push from the owner's own terminal, are unchanged. `pre-push` doesn't judge
  force at all, so the owner's break-glass push still works.
- docs/development-workflow.md gains the rule (`force-push`) in the rules table, and the grant in "What the guard
  grants". The worker and orchestrator skills live outside the repository: the change lists the lines for the owner
  to update.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `development-workflow`: adds "An agent force-pushes only its own pull request's branch, with a lease on its tip"
  and "The guard grants an agent's lease push of its own pull request's branch", and widens "A grant is only for a
  plain gh command" to cover that one git command.

## Impact

- `scripts/guard.py`: a new `force_push` decision in `shell_decisions`, a GitHub read through the session's `gh`
  (as `resolveReviewThread`'s check does), and a second grant path next to `grantable`.
- `scripts/tests/`: tests for each allowed and refused shape, with `gh` and `git ls-remote` answers stubbed.
- `docs/development-workflow.md`: the rules table, "What the guard grants", and "Throwaway repositories".
- `quality-gates.toml`: the `[size.allow]` ceilings for `scripts/guard.py` (256,000) and docs/development-workflow.md
  (109,568) rise to the new size plus 16 KiB (owner, 2026-12-01). The splits stay on #350 and #354.
- The guard is delivered to troupe-run/troupe and troupe-run/website. Each delivery is a plan the owner approves, so
  workers there get the rule once it's delivered.
- Outside the repository (the owner's to change): `~/.claude-troupe/skills/worker/SKILL.md` and
  `~/.claude-troupe/skills/orchestrator/SKILL.md`, which say force-pushes are the owner's.
