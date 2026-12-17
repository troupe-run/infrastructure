## MODIFIED Requirements

### Requirement: The guard grants an agent's lease push of its own pull request's branch
In a Claude Code session, the guard SHALL grant the lease push that "An agent force-pushes only its own pull request's
branch, with a lease on its tip" allows, so it runs without a prompt or auto mode's check. As for a `gh` grant, only a
guard whose every file is identical to `origin/main`'s SHALL grant it, and a person's own `deny` and `ask` rules SHALL
still apply.

#### Scenario: A worker folds review fixes
- **WHEN** an agent runs the allowed lease push of its own pull request's branch, with the guard matching `origin/main`
- **THEN** the command runs without a prompt, in auto mode as well

#### Scenario: A force-push in a throwaway repository
- **WHEN** an agent force-pushes in `troupe-run/infra-probe-<anything>`
- **THEN** the guard allows it but doesn't grant it, and Claude Code decides as it does today

#### Scenario: A guard edited on a branch
- **WHEN** the running `scripts/guard.py`, or any of the modules it imports, differs from the one on `origin/main`
- **THEN** the guard doesn't grant the lease push, and still refuses every other force-push
