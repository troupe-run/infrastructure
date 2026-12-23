## ADDED Requirements

### Requirement: A gh command is judged by the command gh runs
In a Claude Code session, the guard SHALL find a `gh` command's group and subcommand as `gh` does, stepping over the
flags written before each and their values. It SHALL judge every flag the command carries, wherever it's written, as
if written after the subcommand, and the repository `-R`/`--repo` names before the group as one it names after.

#### Scenario: A repository before the group
- **WHEN** an agent runs `gh -R troupe-run/troupe pr list`, `gh --repo troupe-run/troupe pr list` or
  `gh pr -R troupe-run/troupe list`
- **THEN** the command is allowed, as `gh pr list -R troupe-run/troupe` is

#### Scenario: An owner-only act with the repository before the group
- **WHEN** an agent runs `gh -R troupe-run/troupe pr merge 1`
- **THEN** the command is refused as owner-only, as `gh pr merge 1 -R troupe-run/troupe` is

#### Scenario: A throwaway repository before the group
- **WHEN** an agent runs `gh -R troupe-run/infra-probe-x pr merge 1`
- **THEN** the command is allowed, as a write to a throwaway repository

#### Scenario: An owner-only flag before the group
- **WHEN** an agent runs `gh --remove-label=hold issue edit 5`, `gh --show-token=true auth status` or
  `gh --admin=true pr merge 1`
- **THEN** the command is refused as owner-only, as it is with the flag after the subcommand

#### Scenario: A pull request created with the repository before the group
- **WHEN** an agent runs `gh -R <this repository> pr create --body x`, whose description closes no issue
- **THEN** the command is refused under `pr-closes-issue`, as `gh pr create -R <this repository> --body x` is

### Requirement: Only listed flags take a separate value before a gh subcommand
Before a `gh` command's group, or between its group and subcommand, the guard SHALL read only `-R`/`--repo`,
`-c`/`--codespace` and `--repo-owner` as taking the next word as their value, and `--help`, and before the group
`--version`, as taking none. Any other flag written there without `=` SHALL be refused under `gh-allow-list`, with the
fix to write it after the subcommand.

#### Scenario: A host before the group
- **WHEN** an agent runs `gh -h github.com auth token`, which `gh` runs as `gh auth token --hostname github.com`
- **THEN** the command is refused under `gh-allow-list`, and the fix says to write `-h` after the subcommand

#### Scenario: Another flag before the group
- **WHEN** an agent runs `gh --state open pr list` or `gh --hostname github.com api user`
- **THEN** the command is refused under `gh-allow-list`, and the fix says to write the flag after the subcommand

#### Scenario: A flag between the group and the subcommand
- **WHEN** an agent runs `gh pr -h list` or `gh pr --version list`
- **THEN** the command is refused under `gh-allow-list`, and the fix says to write the flag after the subcommand

#### Scenario: A value written in the flag's word
- **WHEN** an agent runs `gh --state=open pr list` or `gh -Rtroupe-run/troupe pr list`
- **THEN** the command is judged as `gh pr list` with that flag, and allowed

#### Scenario: Help with nothing after it
- **WHEN** an agent runs `gh -h`, `gh --help` or `gh --version`
- **THEN** the command goes ahead

### Requirement: The grant covers a gh command with its repository before the group
The guard SHALL grant a plain `gh` command whose group and subcommand are on the granted list when flags before the
group or subcommand are ones it reads, as it grants the same command with those flags after the subcommand.

#### Scenario: A granted read with the repository first
- **WHEN** an agent runs `gh -R troupe-run/troupe pr list`
- **THEN** the guard grants it, so it runs without a prompt

### Requirement: git's global options are read as git reads them
In a Claude Code session, the guard SHALL find a git command's subcommand by stepping over git's global options and
the values of those that take one: `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--config-env`,
`--shallow-file` and `--attr-source`. A global option git doesn't list SHALL make the command `command-unparseable`.

#### Scenario: A force-push after a namespace
- **WHEN** an agent runs `git --namespace x push --force origin main`
- **THEN** the command is judged as a force-push, and refused

#### Scenario: Skipping the hooks after a global option
- **WHEN** an agent runs `git --namespace x commit -n` or `git --attr-source HEAD commit -n`
- **THEN** the command is refused under `skip-hooks`

#### Scenario: An option git doesn't list
- **WHEN** an agent runs `git --frobnicate x status`
- **THEN** the command is refused as `command-unparseable`

#### Scenario: Known options with no value
- **WHEN** an agent runs `git --no-pager log` or `git -C ../other --git-dir=.git status`
- **THEN** the command is allowed

### Requirement: A hooks path set from the environment is refused
In a Claude Code session, a git command that sets `core.hooksPath` through `--config-env`, in either form, SHALL be
refused under `skip-hooks`, since the guard can't read the value the environment variable holds.

#### Scenario: Setting the hooks path from a variable
- **WHEN** an agent runs `git --config-env core.hooksPath=HOOKS commit` or
  `git --config-env=core.hooksPath=HOOKS commit`
- **THEN** the command is refused under `skip-hooks`

#### Scenario: Another setting from a variable
- **WHEN** an agent runs `git --config-env user.name=NAME status`
- **THEN** the command is allowed
