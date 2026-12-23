# Proposal

## Why

The guard refuses `gh -R troupe-run/troupe pr list` (#601). `gh_decision` steps over leading words that start with `-`,
but not over a flag's value, so it reads `troupe-run/troupe` as the command group, which isn't on the allow-list. The
refusal names the wrong command, and a session that follows its fix asks for something it doesn't need.

Looking for the whole class of this bug found worse: places where the guard reads a command differently from the
program that runs it, and allows what it would refuse if the same words were written in the usual order:

- `gh --remove-label=hold issue edit 5` and `gh --show-token=true auth status` are allowed. gh passes every flag to
  the command it finds, wherever the flag is written, but the guard checks only the words after the subcommand.
  Written after it, both are refused as owner-only.
- `gh -h github.com auth token` is allowed, and prints the token. gh's own `--help` has no `-h` shorthand, so gh
  reads `-h github.com` as a flag and its value, and `auth token`'s own `-h` is `--hostname`. The guard allows any
  command with `-h` before the group, as a help request.
- `git --namespace x push --force origin main` isn't judged as a push, and `git --namespace x commit -n` isn't judged
  as a commit. git takes a separate value for 8 global options, and the guard knows 4, so it reads `x` as the
  subcommand. `git --config-env core.hooksPath=VAR commit` moves the hooks path without skip-hooks noticing.
- Once `gh -R … pr create` is allowed, pr-closes-issue would skip it: it checks only `gh pr create` written in that
  order.

## What Changes

- **One reader for gh's command words**, used by the gh allow-list, pr-closes-issue and the grant. It finds the group
  and subcommand the way gh does (gh 2.108.0, cobra 1.10.2), and returns every other word, flags written before the
  group included, for the checks to judge.
  - Before the group, or between the group and the subcommand, only `-R`/`--repo`, and for `codespace` its
    `-c`/`--codespace` and `--repo-owner`, take a separate value. `--flag=value` and `-Rvalue` carry their value in the word.
  - The on/off flags: `--help` and `--version` before the group, and `--help` between the group and the subcommand.
    gh defines these, and nothing else at those levels.
  - Any other flag written there with a separate value is refused under `gh-allow-list`, and the fix says to write it
    after the subcommand. That includes `-h` (`gh -h github.com auth token`) and `--version` after the group
    (`gh pr --version list`). `gh -h` with nothing after it is still a help request.
  - `gh -R troupe-run/troupe pr list` and `gh pr -R troupe-run/troupe list` are allowed. `-R` before the group names
    the repository for the throwaway exemption, and for pr-closes-issue's choice of repository.
  - **BREAKING** for a command that wrote some other flag-and-value before the subcommand, such as
    `gh --hostname github.com api user`. gh runs it, but the guard now refuses it with the fix to write the flag after
    the subcommand.
- **The grant covers the leading-flag shape**: `gh -R troupe-run/troupe pr list` runs without a prompt, as
  `gh pr list -R troupe-run/troupe` does.
- **git's global options are read from git's full table** (git 2.56.1, `handle_options` in git.c). `-C`, `-c`,
  `--git-dir`, `--work-tree`, `--namespace`, `--config-env`, `--shallow-file` and `--attr-source` take a separate
  value. An option that isn't in the table makes the command `command-unparseable`. git itself rejects such an
  option, so only a newer git's new option is refused.
- **skip-hooks refuses `--config-env` that sets `core.hooksPath`**, in either form, since its value comes from an
  environment variable the guard can't read.
- **`docs/development-workflow.md` says so**, in the `gh-allow-list`, `skip-hooks` and `command-unparseable` rows.
- **The pinned test is updated**: `gh -R troupe-run/troupe pr list` is allowed. Each fail-open above is pinned with a
  test.

## Capabilities

### New Capabilities

- `guard-commands`: which git and gh commands the guard's Claude rules reach, and how it reads their words. It holds
  the new requirements for flags before a gh subcommand, git's global options and `--config-env`. It also takes
  `development-workflow`'s "The rules reach every command a shell line runs" and "A git or gh command the guard can't
  read is refused", word for word, so how the guard reads commands has one home. Synced into
  `development-workflow`, the new requirements took that spec past its size ceiling (owner, 2026-12-23: split, don't
  raise).

### Modified Capabilities

- `development-workflow`: the two requirements above are removed, moved to `guard-commands`, and its `size.allow`
  ceiling is lowered to match.

## Impact

- `scripts/guard_gh_words.py` (the reader), `scripts/guard_gh.py` (`gh_decision`, `_gh_command_decision`),
  `scripts/guard_pr.py` (`pr_closes_issue`), `scripts/guard_claude.py` (the gh grant), `scripts/guard_shell.py`
  (`_git_subcommand`, `skip_hooks`, `shell_decisions`' git option check), and their tests under `scripts/tests/`.
- `docs/development-workflow.md`, `docs/guard-commands.md` (the section on which commands the guard reads, moved),
  `README.md` and `quality-gates.toml`.
- The delivered guard modules in every `guard_targets` repository: troupe-run/troupe, troupe-run/website and
  troupe-run/claude-plugins (an apply after the merge). Their sessions read commands this way only once that apply has
  run.
