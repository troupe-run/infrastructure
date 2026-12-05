# Design

## Context

The guard sorts every `gh` command in a Claude Code session against the tables in `scripts/guard.py` (spec:
development-workflow, "Agents' gh commands are allow-listed"). `GH_READS` and `GH_WORKFLOW_WRITES` are the allow-list.
`GH_GRANTED` is that list minus `GH_NOT_GRANTED`, and the hook answers "allow" for a granted command, so it runs without
a prompt or auto mode's check. A command's key is its group and first non-flag word, so `("event", "listen")`, and the
flags after it don't change the verdict unless a table looks at them (only `auth status --show-token` and the owner-only
flags do). `GH_BUILTIN_GROUPS` is the list of `gh`'s own groups whose `--help` goes ahead. It was taken from `gh`
2.102.0, and `event` arrived later: `gh` 2.106.1 lists it as "Listen to GitHub events (preview)".

`gh help event listen` (2.106.1) says what the command does. It waits for events on one pull request, prints each as a
line of JSON, and by default exits after the first. `--count` and `--follow` change how many it waits for, and
`--timeout` stops it with exit status 8. It "creates a subscription for the resource and event types, or reuses an
existing one". A subscription expires after 24 hours, and an account can hold only a limited number at once.
`--subscription <id>` listens to one that already exists. `gh event subscription` has `create`, `delete`, `list` and
`view`.

## Goals / Non-Goals

**Goals:**

- `gh event listen`, with any of its flags, is allowed and granted, as the other reads are.
- `gh event --help` and `gh event listen --help` go ahead as help requests.

**Non-Goals:**

- `gh event subscription`, any subcommand. Not requested, and `create`/`delete` are writes to the account.
- Bringing `GH_BUILTIN_GROUPS` up to date with `gh` 2.106.1 as a whole. `environment` is also new since 2.102.0, but
  it's a separate group that would need its own check (below, D2).
- Teaching agents when to listen rather than poll. That's for the orchestration guidance, not the guard.

## Decisions

### D1. `("event", "listen")` goes in `GH_READS`, and so is granted

It waits and prints. It writes nothing to a repository, issue, pull request, project or run, which is what the
allow-list's split between reads and writes is about. Putting it in `GH_READS` makes it granted too, because nothing
puts it in `GH_NOT_GRANTED`. The commands there keep Claude Code's own check because they write local files anywhere
(`run download`, `repo clone`), or start, stop or check out something. `event listen` does none of that, and a prompt
for every wait would push agents back to polling.

Its one side effect is the account-level subscription it creates or reuses. That's comparable to what a read already
costs, such as rate limit, rather than to a workflow write. It touches no repository, it expires on its own after 24
hours, and an agent's command can't make it last longer or reach anyone else. The owner's decision on #477 is to allow
listening, and asked about the subscription, the owner confirmed on 2026-12-05 that the decision covers it. The worst case is
using up the account's subscription quota for a day, which costs only further listens, and polling still works.

Alternative considered: a new table (`GH_WAITS`) for commands that hold an account-level resource. Rejected: one
command doesn't justify a third category, and the verdict would be the same.

Alternative considered: allowing only `--resource` and refusing `--subscription <id>`. Rejected: listening to an
existing subscription creates nothing, so it's the lighter form, not the riskier one.

### D2. `event` joins `GH_BUILTIN_GROUPS`, nothing else does

Without it, `gh event listen --help` is refused, which is how this session first tried to read the command's help.
The docstring asks whoever adds a group to check whether its commands hand their arguments to another program
(DisableFlagParsing), which would put them in `GH_HELP_FORWARDED`. `gh event`'s help lists only `listen` and
`subscription`, and both print their own help with flags, so neither forwards. The docstring says which `gh` version
`event` was taken from. `environment` is left for its own change, so that this one adds only what #477 needs.

### D3. Tests live beside the other reads, with and without `--timeout`

`scripts/tests/test_guard_gh.py` gets the issue's exact command with `--timeout 30m`, the same without it, and the
`--follow`, `--count` and `--subscription` forms, all allowed. It also gets each `gh event subscription` subcommand,
refused under `gh-allow-list`, and `gh event --help` and `gh event listen --help`, allowed. `scripts/tests/test_guard_grants.py`
checks that the issue's command, with `--timeout`, is granted through the hook, not just allowed. Each test is written
before the change to the table, and seen to fail on the unchanged guard.

## Risks / Trade-offs

- [`gh` changes what `event listen` does, for example to write somewhere] → It's a preview command. The allow-list is
  keyed on the command's name, as every entry is. A later `gh` that changes it would need a change here, the same as
  for any other read.
- [An agent runs `--follow` with no `--timeout` and blocks its own Bash call] → The guard judges what a command does
  to the org, not how long it takes. The Bash tool's own timeout ends it.
- [troupe and website sessions keep being refused until the apply] → Delivery is the usual path. The PR says so.

## Migration Plan

Merge, then the owner approves the apply that delivers `scripts/guard.py` to troupe and website. Rolling back is
reverting the commit and delivering again.
