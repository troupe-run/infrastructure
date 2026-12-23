# guard-commands Specification

## Purpose

Which git and gh commands the guard's Claude rules reach, and how it reads their words: the commands a shell line
runs, nested ones included, the flags written before a gh subcommand and git's global options, and what it refuses
when it can't read a command. The rules themselves are `development-workflow`.

## Requirements

### Requirement: The rules reach every command a shell line runs
In a Claude Code session, every rule for git and gh commands SHALL apply to each git or gh command a Bash or
PowerShell command would run, wherever it sits, read by that shell's rules, and SHALL decide it as it decides the
same command run on its own: the same rule, message and fix. A command that holds no nested command SHALL get the
decision it got before.

#### Scenario: An owner-only command in a command substitution
- **WHEN** an agent runs any of `out=$(gh repo delete troupe-run/x --yes)`, `echo "$(gh repo delete troupe-run/x
  --yes)"`, ``x=`gh auth token` `` or `echo $(gh pr merge 1 --admin)`
- **THEN** the command is refused as `owner-only`, with the message `gh repo delete troupe-run/x --yes`,
  `gh auth token` or `gh pr merge 1 --admin` gets on its own

#### Scenario: Nested substitutions
- **WHEN** an agent runs a git or gh command that a rule refuses inside a substitution inside another substitution,
  such as `echo "$(echo $(gh auth token))"` or ``echo $(echo `gh auth token`)``
- **THEN** the command is refused, as the innermost command is on its own

#### Scenario: Process substitution and parameter defaults
- **WHEN** an agent runs `cat <(gh auth token)` or `echo "${T:-$(gh auth token)}"`
- **THEN** the command is refused as `owner-only`

#### Scenario: A heredoc the shell expands
- **WHEN** an agent runs `cat <<EOF` with a body line `$(gh auth token)`, its delimiter unquoted
- **THEN** the command is refused as `owner-only`

#### Scenario: A heredoc the shell leaves alone
- **WHEN** an agent runs `cat <<'EOF'` with a body line `$(gh auth token)`
- **THEN** the command goes ahead, since the shell doesn't run the body

#### Scenario: Subshells, groups, loops and conditions
- **WHEN** an agent runs a refused gh command inside `( … )`, `{ …; }`, after `if`, `then`, `else`, `while`,
  `until`, `do` or `!`, or in a function's body (`f(){ gh auth token; }`)
- **THEN** the command is refused, as the gh command is on its own

#### Scenario: Wrappers that run the command as written
- **WHEN** an agent runs a refused gh command after `time`, `command`, `exec`, `env` (with its assignments and
  options), `nice`, `nohup`, `timeout` with a duration, or zsh's `noglob` or `nocorrect`
- **THEN** the command is refused, as the gh command is on its own

#### Scenario: A shell's command string
- **WHEN** an agent runs `bash -c "gh auth token"`, `sh -c 'gh auth token'`, `zsh -c "gh auth token"` or
  `eval "gh auth token"`
- **THEN** the command is refused as `owner-only`

#### Scenario: A script fed to a shell by a heredoc
- **WHEN** an agent runs `bash <<'EOF'` with a body line `gh auth token`
- **THEN** the command is refused as `owner-only`, whatever the delimiter's quoting

#### Scenario: Git's hooks skipped from inside another command
- **WHEN** an agent runs `(git commit --no-verify -m 'fix: x')` or `x=$(git commit --no-verify -m 'fix: x')`
- **THEN** the command is refused as `skip-hooks`

#### Scenario: A pull request opened inside a substitution
- **WHEN** an agent runs `url=$(gh pr create --title t --body 'no closing line')` in the session's repository
- **THEN** the command is refused as `pr-closes-issue`

#### Scenario: Reads inside other commands
- **WHEN** an agent runs a command whose nested git and gh commands are all allowed, such as
  `git log $(git merge-base main HEAD)..HEAD`, `cd "$(git rev-parse --show-toplevel)"` or
  `for n in 1 2; do gh issue view $n; done`
- **THEN** the command goes ahead

#### Scenario: A description built by the shell
- **WHEN** an agent opens a pull request with `--body "$(cat <<'EOF' … EOF)"` whose text outside the substitution
  closes no issue
- **THEN** the request is refused as `pr-closes-issue` with the message for a description built by the shell, as
  before, and the `cat` inside it isn't refused

#### Scenario: Words that only name git or gh
- **WHEN** an agent runs a command that names git or gh only as data, such as `which gh git`, `command -v gh`,
  `type gh`, `echo gh`, `grep -n "git" notes.md` or `for c in gh git; do echo $c; done`
- **THEN** the command goes ahead

#### Scenario: PowerShell subexpressions and script blocks
- **WHEN** an agent runs, through the PowerShell tool, `$t = $(gh auth token)`, `@(gh auth token)`,
  `& gh auth token`, `1..2 | ForEach-Object { gh auth token }` or `Start-Job { gh auth token }`
- **THEN** the command is refused as `owner-only`, since every script block is read as commands

#### Scenario: PowerShell command strings
- **WHEN** an agent runs, through the PowerShell tool, `Invoke-Expression "gh auth token"`, `iex 'gh auth token'`,
  `pwsh -Command "gh auth token"`, `powershell -c "gh auth token"`, `cmd /c gh auth token`, or
  `pwsh -EncodedCommand` with `gh auth token` encoded as PowerShell encodes it (base64 of UTF-16LE)
- **THEN** the command is refused as `owner-only`

#### Scenario: PowerShell's backtick is an escape
- **WHEN** an agent runs, through the PowerShell tool, ``Write-Output "a`nb"; git status``
- **THEN** the command goes ahead, since the backtick escapes a character and runs nothing

#### Scenario: A nested command is never granted
- **WHEN** an agent runs a granted gh command inside a substitution or a group, such as `n=$(gh issue view 1)`
- **THEN** the guard doesn't grant it, and Claude Code decides as it would without the guard

### Requirement: A git or gh command the guard can't read is refused
In a Claude Code session, a Bash or PowerShell command that would run git or gh in a way the guard can't read SHALL
be refused, never allowed, with a message that says the guardrails can't read it there and to run the git or gh
command on its own. A command the guard can't read that never mentions git or gh SHALL go ahead.

#### Scenario: Run by another program
- **WHEN** an agent runs git or gh through a program that isn't known to run its arguments as written, such as
  `echo 1 | xargs gh issue view`, `sudo gh auth status`, `find . -name x -exec git add {} \;` or
  `docker run img git status`
- **THEN** the command is refused as `command-unparseable`, and the message says to run the git or gh command on its
  own

#### Scenario: A program named by an expansion
- **WHEN** an agent runs a command whose program is a shell expansion and that mentions git or gh, such as
  `G=gh; $G auth token`
- **THEN** the command is refused as `command-unparseable`

#### Scenario: A shell reading its commands from a pipe
- **WHEN** an agent runs `echo 'gh auth token' | bash`, or `bash <<< 'gh auth token'`
- **THEN** the command is refused as `command-unparseable`

#### Scenario: An alias for git or gh
- **WHEN** an agent runs `alias g=gh` in a command
- **THEN** the command is refused as `command-unparseable`

#### Scenario: A substitution the guard can't follow
- **WHEN** an agent runs a substitution whose end the guard can't find for certain, such as one holding a `case`
  statement (`echo $(case x in a) gh auth token;; esac)`), or one with no end
- **THEN** the command is refused as `command-unparseable` if it mentions git or gh, and goes ahead if it doesn't

#### Scenario: A wrapper option the guard doesn't know
- **WHEN** an agent runs gh after a known wrapper with an option the guard doesn't know, such as `env -S 'gh auth
  token'`
- **THEN** the command is refused as `command-unparseable`

#### Scenario: PowerShell that can't be read
- **WHEN** an agent runs, through the PowerShell tool, `Start-Process gh -ArgumentList "auth","token"`,
  `saps git -ArgumentList status` or `$c = 'gh'; & $c auth token`
- **THEN** the command is refused as `command-unparseable`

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
Before a `gh` command's group, or between its group and subcommand, the guard SHALL read only `-R`/`--repo`, and
for `codespace` its `-c`/`--codespace` and `--repo-owner`, as taking the next word as their value, and `--help`, and before the group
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

#### Scenario: A codespace flag before another group
- **WHEN** an agent runs `gh -c 5 pr view`, which `gh` runs as `gh pr view 5 --comments`
- **THEN** the command is refused under `gh-allow-list`, and the fix says to write `-c` after the subcommand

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
