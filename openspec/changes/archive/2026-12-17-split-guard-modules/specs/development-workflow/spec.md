## MODIFIED Requirements

### Requirement: The guard grants the gh commands it allows
In a Claude Code session, the guard SHALL grant a `gh` read or an everyday issue, pull request, comment or project-item
write that no rule refuses, so that it runs without a prompt or auto mode's check. Only a guard whose every file is
identical to `origin/main`'s SHALL grant. Anything else SHALL get no grant, and is refused or left to Claude Code as
before. A person's own `deny` and `ask` rules SHALL still apply to a granted command.

#### Scenario: A routine write is granted
- **WHEN** an agent runs `gh pr ready 74` or `gh issue edit 29 --type Feature`, with the guard matching `origin/main`
- **THEN** the command runs without a prompt, in auto mode as well

#### Scenario: A command the guard allows but doesn't grant
- **WHEN** an agent runs `gh pr checkout 32`, `gh workflow run tofu.yml`, `gh api repos/troupe-run/troupe`, or a
  write to `troupe-run/infra-probe-20261013`
- **THEN** the guard doesn't grant it, and Claude Code decides as it does today

#### Scenario: A guard edited on a branch
- **WHEN** the `scripts/guard.py` running, or any of the modules it imports, differs from the one on `origin/main`,
  or `origin/main` can't be read
- **THEN** the guard grants nothing, and still refuses what its rules refuse

#### Scenario: The person's own rules
- **WHEN** a person's settings hold a `deny` or `ask` rule that matches a command the guard grants
- **THEN** that rule applies: the command is refused or prompts

### Requirement: A pull request is validated for what it touches
For a pull request, and a push to any branch but `main`, the scope SHALL be the main specs and active changes the
commits change. It SHALL be every main spec and active change when the commits change the guard itself
(`scripts/guard.py`, any module it imports, or `.github/workflows/guard.yml`), which pins the OpenSpec version. A spec
that fails but isn't in scope SHALL NOT fail the check.

#### Scenario: A pull request that touches no spec
- **WHEN** a pull request changes only files outside `openspec/` and the guard, and a main spec on its branch fails
  strict validation
- **THEN** `openspec-strict` doesn't fail the `guard` check

#### Scenario: A pull request that touches one spec while another fails
- **WHEN** a pull request changes the main spec `a`, which passes, and the main spec `b`, which it doesn't change,
  fails strict validation
- **THEN** `openspec-strict` doesn't fail the `guard` check

#### Scenario: Archiving a change that leaves a spec failing
- **WHEN** a pull request archives a change and so changes the main spec `a`, which then fails strict validation
- **THEN** the `guard` check fails under `openspec-strict`, naming the spec `a`

#### Scenario: A pull request that moves the OpenSpec version
- **WHEN** a pull request changes `.github/workflows/guard.yml`, `scripts/guard.py` or one of its modules (such as
  `scripts/guard_shell.py`), and a main spec it doesn't otherwise touch fails strict validation with the new version
- **THEN** the `guard` check fails under `openspec-strict`, naming that spec
