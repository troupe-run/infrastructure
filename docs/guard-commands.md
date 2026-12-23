# Which commands the guard reads

This is the part of the development workflow that says which `git` and `gh` commands the guard's Claude rules reach,
and how it reads their words. The rules themselves and the rest of the workflow are in
[development-workflow.md](development-workflow.md).

Every Claude rule reaches every `git` and `gh` command a Bash or PowerShell command would run, wherever it sits, and
decides it as it would the same command run on its own: the same rule, message and fix (read-nested-commands). So
`out=$(gh repo delete troupe-run/x --yes)` is refused as `owner-only`, and `x=$(git commit --no-verify -m 'fix: x')`
as `skip-hooks`, while `git log $(git merge-base main HEAD)..HEAD` goes ahead. The reader is `read_shell` in
`scripts/guard_shell.py`, and its tests check what it reads against what bash, zsh and PowerShell really run.

- **Bash and zsh (the Bash tool):** command substitution (`$(...)` and backticks, in or out of double quotes, nested
  to any depth), process substitution (`<(...)`, `>(...)`, zsh's `=(...)`), `${...}` and arithmetic, a heredoc whose
  body the shell expands, subshells and `{ ...; }` groups, loop, conditional and function bodies, `!`, leading
  assignments and redirections, the wrappers in `SHELL_WRAPPERS` (`time`, `command`, `builtin`, `exec`, `env`,
  `nice`, `nohup`, `timeout`, zsh's `noglob` and `nocorrect`), the `-c` string of `bash`, `sh`, `zsh`, `dash` and
  `ksh`, `eval`'s words, and a heredoc a shell runs as its script.
- **PowerShell (the PowerShell tool):** subexpressions (`$(...)`, `@(...)`, `(...)`), script blocks (`{ ... }`),
  expandable strings and here-strings (`"..."`, `@"..."@`; a backtick is an escape), the `&` and `.` call operators,
  assignments, the command strings of `Invoke-Expression` and `iex`, `pwsh` and `powershell` (`-Command`, and
  `-EncodedCommand` decoded), and `cmd /c`.
- **Words that only name `git` or `gh`** aren't refused: the programs in `DATA_PROGRAMS` (`echo`, `printf`, `which`,
  `type`, `grep`, `rg`, `man`, `for … in`, …), `command -v`, and in PowerShell those in `POWERSHELL_DATA_PROGRAMS`
  (`Write-Output`, `Get-Command`, `Select-String`, PowerShell's keywords). To add one, change the table by pull
  request: a program earns a place only if no option of it runs a word it's given.
- **Flags before a subcommand** are read as `gh` and `git` read them (read-command-flag-values, #601). `gh` finds
  its group and subcommand stepping over `-R`/`--repo` (and for `codespace`, `-c`/`--codespace` and `--repo-owner`)
  and their values, and
  hands every other flag to the subcommand wherever it's written, so `gh -R troupe-run/troupe pr list` is judged as
  `gh pr list -R troupe-run/troupe`, and `gh --remove-label=hold issue edit 5` as owner-only. Any other flag there
  that takes a separate value is refused under `gh-allow-list`, with the fix to write it after the subcommand
  (`read_gh` in `scripts/guard_gh_words.py`, from gh 2.108.0). `git` steps over its global options and the values of
  `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--config-env`, `--shallow-file` and `--attr-source`, from
  git 2.56.1's tables (`GIT_VALUE_OPTIONS` in `scripts/guard_shell.py`); one not in the tables is
  `command-unparseable`.
- **What the guard can't read** is refused under `command-unparseable` when the command mentions `git` or `gh`; see
  its row in [Rules](development-workflow.md#rules).
- **Out of reach:** commands that programs and scripts run themselves (`bash script.sh`, `uv run scripts/check.py`,
  `make`, Python's `subprocess`, a git alias starting with `!`, `source`), and a program's name hidden on purpose,
  such as `$'\x67h'`. These are under [Known gaps](development-workflow.md#known-gaps).
