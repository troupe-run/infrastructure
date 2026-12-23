# Design

## Context

See proposal.md, "Why", for the five gaps. This section says how gh and git read the words before a subcommand, from
their source, and how the guard reads them today.

**gh** (2.108.0, built on cobra 1.10.2, `internal/ghcmd/cmd.go` → `rootCmd.ExecuteContextC`). Cobra's `Find` walks the
command tree one level at a time. At each level, `stripFlags` steps over flag words. A word `--name` or `-x` (two
characters) written without `=` takes the next word as its value, unless that level's flag set knows it as an on/off
flag. A longer word (`--name=v`, `-Rvalue`, `-abc`) takes none. `--` ends the search. The first other word is looked
up as a subcommand. `argsMinusFirstX` then removes just that word, and the found command gets every remaining word,
in order, to parse with its own flags. So a flag written before the group is the subcommand's flag. The flags gh
defines at those levels:

- the root: `--help` (persistent, `pkg/cmd/root/root.go:103`, with no `-h` shorthand) and `--version` (local);
- groups: `-R`/`--repo` (`cmdutil.EnableRepoOverride`, on pr, issue, run, release, workflow, …), and on codespace
  `-c`/`--codespace`, `-R`/`--repo` and `--repo-owner`. Each takes a value. No group defines an on/off flag.

Several subcommands define flags that collide: `auth token`, `auth status`, `auth login` and others have
`-h`/`--hostname`, the `config` commands have `-h`/`--host`, and `issue artifact download`/`view` have an int
`--version`. So `gh -h github.com auth token` runs `auth token --hostname github.com`.

**git** (2.56.1, `handle_options` in git.c) reads global options until the first word that doesn't start with `-`.
`-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--config-env`, `--shallow-file` and `--attr-source` take the
next word as their value. `--git-dir=`, `--work-tree=`, `--namespace=`, `--config-env=`, `--attr-source=`,
`--list-cmds=` and `--exec-path[=…]` carry it in the word. The rest take none. `-h`, `--help`, `-v` and `--version` stop
the loop and run `git help` or `git version`. Any other option is "unknown option", and git exits.

**The guard today.** `gh_decision` (`scripts/guard_gh.py`) steps over leading words that start with `-`, returns
ALLOW at once for `-h`, `--help` or `--version`, takes the next word as the group and the one after as the subcommand
when it isn't a flag, and judges only the words after the subcommand. `pr_closes_issue` (`scripts/guard_pr.py`) looks
only at `args[:2] == ["pr", "create"]`. The gh grant (`scripts/guard_claude.py`) takes `words[1]` and `words[2]` as the
key and grants nothing with a flag there. `_git_subcommand` (`scripts/guard_shell.py`) steps over every leading `-`
word and takes the next word as a value only after `-c`, `-C`, `--git-dir` and `--work-tree`. `skip_hooks` and
`judge_force_push` both use it.

## Goals / Non-Goals

**Goals:**

- The guard finds the same group and subcommand gh finds, or refuses. It never finds a different one and allows it.
- Every flag a gh command carries is judged, wherever it's written.
- The guard finds the same git subcommand git finds, or refuses.

**Non-Goals:**

- Words between a subcommand and a deeper one (`gh issue artifact --version 3 download`, `gh repo deploy-key -R x
  add`). The allow-list keys on group and subcommand, and judges what follows as that command's arguments, as before.
- The options of git subcommands. `git push`'s own options are already read from a table (`PUSH_VALUE_OPTIONS`).
- Copying cobra's reading of flags it doesn't know (owner, 2026-12-23, option B rejected; D2).

## Decisions

### D1. One reader for gh's command words

A function in `scripts/guard_gh_words.py` reads `gh`'s arguments into a `GhWords`: the group (or none), the subcommand
(or none), `rest` (every other word in its original order, flags written before the group included), and a refusal
(the first flag the reader can't step over, or none). `rest` is what cobra hands the found command: the arguments with
the group word and the subcommand word removed. Keeping the order matters. `gh -R x pr create --body` is
`[-R, x, --body]` to gh, and moving the leading flags to the end would make `--body` read `-R` as its value.

`gh_decision`, `pr_closes_issue` and the grant all call it, so the three can't read a command differently. The help
check (`gh_help_request`) stays as it is: it already refuses to treat a command as help when any word before the help
flag is a flag.

Alternative considered: patching each caller's own loop. Rejected: that's how the three came to disagree.

### D2. A fixed list of value flags, and a refusal for the rest

Before the group, the reader steps over:

- `-R`, `--repo`, `-c`, `--codespace` and `--repo-owner`, and the word after each, as their value. codespace's
  three count only when the group is `codespace`; before any other group they're a refusal. gh hands them to the
  subcommand, and there `-c` may be on/off (`pr view`, `pr review`, `pr status`, `issue view` and `repo create`
  define `-c` as one), so their value would become the subcommand's argument. `-R` is a value wherever it's
  defined;
- `--help`: the command is a help request, and gh_decision allows it, as today. cobra checks `--help` before it runs a
  command, so whatever follows, gh prints help;
- `--version`, with no value. It's kept in `rest`, so the command after it is judged. On its own it's allowed;
- any other word that starts with `-` and carries its value in the word: `--name=value`, and a short flag longer than
  two characters (`-Rvalue`, `-abc`). Each is kept in `rest`.

Any other word that starts with `-` is a refusal: a `--name` or two-character `-x` not listed above (`-h`, `--state`,
`--hostname`), and `--` or `-`. Between the group and the subcommand the same holds, except that `--version` there is
a refusal too, since no group defines it. Only `--help` is on/off at that level.

The refusal is `gh-allow-list`, with the problem "`gh` reads `<flag>` before the subcommand as taking the next word as
its value, so the guard can't tell which command runs" and the fix "Write `<flag>` after the subcommand, as in
`gh <group> <subcommand> <flag> …`."

When nothing follows the flags (`gh -h`, `gh -R x`, `gh --version`), there's no group, and the command is allowed as
today: gh runs no subcommand.

Owner's decision, 2026-12-23 (Q1 A, relayed by the orchestrator). Option B (any flag cobra doesn't know takes a value)
was rejected because it depends on gh adding no on/off flag to a group. If a group gained one, `gh <group> --flag
<write> <read>` would read as the read and be allowed. The fixed list fails the other way: a new value flag is
refused until it's added. `-h` was first proposed as on/off. The source showed gh reads it as taking a value, so it's a
refusal, as part of the same decision (orchestrator, 2026-12-23).

### D3. The rest is judged as the subcommand's arguments

`_gh_command_decision` and `_gh_api_decision` get `rest` in place of the words after the subcommand. So
`flagged_owner_only` sees `--remove-label=hold` and `--admin=true`, the `auth status` check sees `--show-token=true`,
and `_gh_repository` sees `-R` written before the group, so a throwaway repository named there is exempt.

`gh api` takes no `-R`, so gh refuses `gh -R x api …` ("unknown shorthand flag"). The guard still mustn't read the
`-R` value as the endpoint. The api reader's value flags (`GH_API_VALUE_FLAGS`, used to find the endpoint) gain
`-R` and `--repo`, so `-R x` is stepped over there too. codespace's flags don't join them: they never reach `api`
(D2), and `-c` there would swallow `repo create`'s name, since `GH_REPO_VALUE_FLAGS` is built from the same set and
`repo create -c` is `--clone`.

### D4. pr-closes-issue and the grant use the reader

`pr_closes_issue` checks `(group, sub) == ("pr", "create")` and reads `rest`, so `pr_target` finds `-R` before the
group. The grant keys on `(group, sub)` from the reader, grants nothing the reader refuses, and reads files from
`rest`. The hook's message ("gh pr list is on the guard's allow-list (granted)") names the reader's group and
subcommand, not `words[1]` and `words[2]`. Owner's decision, 2026-12-23 (Q3 A).

### D5. git's global options from git's own table

`_git_subcommand` reads from three tables built from git.c: the options that take the next word (8), the prefixes that
carry a value in the word, and the options that take none. It also returns the first word it couldn't place, or none.
A new check in `shell_decisions` turns that word into a `command-unparseable` refusal: "git's global option `<word>`
isn't one the guard knows, so it can't tell which git command runs", with the fix to run it without that option. git
itself exits on an unknown option, so today this only refuses what git would refuse too. After a newer git adds an
option, the guard refuses it until the table has it. Owner's decision, 2026-12-23 (Q2 A).

`-h`, `--help`, `-v` and `--version` take no value in the table, and the reader goes on to the next word, as today.
git would run `git help <word>`. The guard judges `<word>` as the command, which can only refuse a help request, never
allow something else.

Alternative considered: stepping over unlisted options with no value, as today. Rejected: that's how `--namespace`
came to hide the subcommand.

### D6. skip-hooks and --config-env

`skip_hooks` already refuses `-c core.hooksPath=<elsewhere>`. It now also refuses `--config-env core.hooksPath=<var>`
and `--config-env=core.hooksPath=<var>`, whatever the variable. The guard can't read the value, so it can't tell it's
the repository's own hooks path. The key is matched case-insensitively, as for `-c`.

### D7. A `guard-commands` capability holds how the guard reads commands

The new requirements, synced into `development-workflow`, took its main spec from 102,624 to 108,381 bytes, past its
`size.allow` ceiling of 103,424. The owner's direction is to split such a file, not raise its ceiling (2026-12-23,
as for xrepo-blocked-by and openspec-2-4-1). A new `guard-commands` capability, named like `docs/guard-commands.md`,
takes the five new requirements and, word for word, the two that already said how the guard reads commands: "The
rules reach every command a shell line runs" and "A git or gh command the guard can't read is refused". After the
sync, `development-workflow` is 94,956 bytes, and its ceiling is lowered to 95,232, the next KiB, in the archive
commit. Before the archive the main spec is unchanged, so a lower ceiling would fail there.

Alternative considered: only the five new requirements in `guard-commands`. Rejected by the owner (A+): two homes for
how the guard reads a command, and no room freed in a file that already needs a ceiling.

## Risks / Trade-offs

- [A session writes a flag before the subcommand that gh would accept, such as `gh --hostname github.com api user`]
  → It's refused with the fix to move the flag, which is a one-word edit. No such use is in the docs or skills, which
  write flags after the subcommand.
- [gh adds a group flag, or git a global option] → The guard refuses commands using it until the table has it. The
  tables' docstrings name the gh and git versions they were read from, and say what to check when updating.
- [The help shortcut for `--help` before the group stays] → cobra prints help when `--help` is set, before it runs
  anything, so allowing it can't run a command. A `--help` that is `-R`'s value (`gh -R --help pr merge 1`) is read
  as the value, and the command is judged.

## Migration Plan

The guard modules are delivered to every `guard_targets` repository (troupe, website and claude-plugins) by the apply
after the merge, once CI is green on all three OSes and each delivery preview passes. The plan shows the changed
modules updated in place in each target. Rollback is a revert on main, delivered the same way.
