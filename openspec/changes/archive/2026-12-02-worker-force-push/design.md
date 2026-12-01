# Design

## Context

See proposal.md, "Why". The guard's Claude Code hook (`claude-pre-tool-use`) already reads every git and gh command a
shell line runs (`read_shell`, "The rules reach every command a shell line runs"). It refuses through
`shell_decisions` and grants through `grantable` + `guard_is_reviewed` ("What the guard grants"). It has one rule that
reads GitHub before it decides: `resolveReviewThread` reads the conversation through the session's own `gh`, with a
time limit (`REVIEW_LOOKUP_TIMEOUT_SECONDS`), and refuses when the read fails.

GitHub already refuses a non-fast-forward push to the default branch for everyone ("protect main"), and reserves
release-please's and Dependabot's branches to their Apps with `creation`/`update` rules. A pull request's branch has
no rule. This GraphQL query, run 2026-12-01, returned everything the rule needs in one read:

```graphql
repository(owner: $owner, name: $name) {
  defaultBranchRef { name }
  ref(qualifiedName: "refs/heads/<branch>") {
    target { oid }
    branchProtectionRule { pattern }
    rules(first: 1) { totalCount }
  }
  pullRequests(headRefName: "<branch>", states: OPEN, first: 20) {
    nodes { number headRepository { nameWithOwner } }
  }
}
```

That's `PUSH_TARGET_QUERY` in `scripts/guard.py`. The probe on 2026-12-01 listed the rules' `type`s, and the guard asks
only for their count, since any rule makes the branch protected.

troupe's `python-current-minus-one` came back with no rules, no protection rule and one open pull request from
`troupe-run/troupe`. infrastructure's `main` came back with six rules, and a Dependabot branch with `UPDATE` and
`CREATION`.

## Goals / Non-Goals

**Goals:**
- One rule, `force-push`, in the Claude Code hook only, judging every `git push` that can rewrite a remote branch.
- One grant for the single allowed shape, under the conditions a `gh` grant already has.

**Non-Goals:**
- Judging force in `pre-push` or the GitHub check. A git hook can't tell an agent from the owner, and the owner's
  terminal force-push is the break-glass. GitHub's rulesets already protect `main` and the Apps' branches.
- Reading a force from config: `remote.<name>.push` refspecs with `+`, `push.default`, or git aliases. The guard reads
  commands, not config. An alias that runs `push --force` is a git subcommand the guard doesn't know, and the rule
  can't see it. That's the same gap as every other git rule, and noted under Risks.
- Branch deletion (`--delete`, `:branch`). It isn't a force-push. Inside the allowed shape it's refused as an extra
  refspec. Elsewhere it's unchanged.

## Decisions

**D1. What counts as a force-push.** A `git push` (after git's global options) is judged when any of these is true:
- it has `-f`, `--force`, `--mirror`, `--force-with-lease[=...]` or `--force-if-includes`;
- a short-option cluster contains `f` (`-uf`);
- a positional refspec after the remote starts with `+`.

Anything else is an ordinary push and this rule says nothing (ALLOW). `--no-force-with-lease`/`--no-force` with no
other force option is ordinary. *Alternative:* judge every push by asking GitHub whether it fast-forwards. Rejected:
it costs a network read on every push, and the hook can't know the local tip a push will send before git resolves it.

**D2. The one allowed shape**, read word by word. A program-level prefix is refused as "anything added":
- `git [-C <dir>] push --force-with-lease=<branch>:<sha> [--force-if-includes] origin <src>:<branch>|<branch>`.
- `<src>` is `HEAD` or `<branch>`. The options may come in either order, but come before the remote.
- `<sha>` must match `[0-9a-f]{40}` (or 64, for a SHA-256 repository).
- `-C <dir>` resolves against the payload's cwd, and the branch, `origin`'s URL and the remote-tracking ref are read
  from that directory.
- Any other option, a second refspec, `--` or a remote other than the literal `origin` is refused, with the allowed
  command as the fix. A strict shape keeps the check small enough to be sure of. A worker never needs more.

**D3. Order of checks, cheapest first.** Each failing check is its own refusal, with its own fix:
1. If the push's remote (named or URL) is a deletable throwaway repository, ALLOW, whatever the shape.
2. The shape (D2), offline.
3. The checked-out branch (`current_branch` of the push's directory) equals `<branch>`, offline.
4. `origin`'s URL names a github.com repository (`normalise_repository`).
5. One GraphQL read (above), through `gh api graphql` with `REVIEW_LOOKUP_TIMEOUT_SECONDS`.
6. Then, in this order:
   - not the default branch;
   - no `branchProtectionRule` and no `rules` (*protected*);
   - at least one open pull request whose `headRepository` is `origin`'s repository;
   - `ref.target.oid == <sha>`. A missing `ref` means the branch isn't on GitHub, so there's nothing to force.

The fix text gives the allowed command with the real values. For a force without a lease, or a bare lease, the SHA is
`refs/remotes/origin/<branch>` read locally, which is the tip the agent last fetched. It's never GitHub's live tip,
so the agent can't copy a SHA it hasn't seen into a lease. When the remote-tracking ref is missing, the fix says
`git fetch origin <branch>` first. For a stale lease, the fix says to fetch, `git log <sha>..origin/<branch>`, and
rebase onto what's new.

*Alternative:* skip the tip check and let git's own lease refuse a stale SHA. Rejected: the owner asked for the check
(#452), and git's message ("stale info") doesn't say what to do. The read is needed for the pull request and
protection checks anyway.

**D4. GitHub read failures refuse.** Any of these is a refusal naming what couldn't be read ("A force-push the guard
can't check against GitHub is refused"; see the rule on malformed input):
- no `gh`;
- a non-zero exit or a timeout;
- an answer that isn't JSON;
- a missing `repository`.

A read is made only for a command that passed D2 and D3's offline checks, so a broken network never slows an ordinary
push. One process reads at most once per (repository, branch). `shell_decisions` and the grant share the answer
through a small module-level cache.

**D5. The grant.** `run_claude_pre_tool_use` grants when one of these holds:
- `grantable` (the gh path), or
- the new `grantable_push`.

`grantable_push` needs all of these:
- the Bash tool;
- `_plain_shell_text(command)`;
- `shlex.split` gives exactly the allowed shape;
- `force_push(...)` is ALLOW and not because of the throwaway exemption;
- no other rule refuses;
- `guard_is_reviewed(root)`.

The reason text says `guard: a lease push of this branch's own pull request (granted)`. A grant isn't made for the
throwaway exemption, because auto mode should still look there, as for a throwaway's `gh` writes.

**D6. The rule's name and override.** The rule is `force-push`. It's overridable like every rule, by the owner in
their own terminal. Its refusals use the existing `Decision(rule, problem, fix)`, so "Refusals name the rule and the
fix" holds with no new code.

**D7. Tests stub GitHub at one seam.** The read goes through one function, `read_push_target(repository, branch)`.
Tests replace it (monkeypatch) with canned answers, built from the 2026-12-01 payloads above, so no test touches the
network. Each scenario in the spec delta gets a test named for what it checks. One hypothesis property test generates
push argument lists with force options mixed in and checks two things against an independent oracle:
- every command the oracle calls a force is either the allowed shape or refused;
- no ordinary push is judged.

The oracle is `git push`'s option table, written out separately ("differential-test rewrites").

## Risks / Trade-offs

- [A force hidden in config or an alias isn't seen] → D1's non-goal. GitHub still protects `main` and the Apps'
  branches. What's left is another agent's or person's pull request branch, which a lease-less overwrite could clobber.
  The docs say so, so nobody relies on the rule for more than it checks.
- [The tip check races a push made just after the read] → git's own lease still compares atomically at push time,
  against the SHA the agent wrote, so a race fails safe.
- [Network latency on a force-push] → one GraphQL read, only for force-pushes, with the same 20-second limit the
  review read has.
- [Delivered copies] → troupe and website get the rule only through a guard delivery the owner approves. Until then
  their workers still hand force-pushes to the owner. The delivered guard.py must stay ASCII.
- [A worker leases a SHA without looking] → the fix prints the remote-tracking SHA the worker last fetched, not
  GitHub's tip. A stale-lease refusal tells it to look at the new commits before rebasing.

## Migration Plan

Merge → the guard on `origin/main` grants here at once. Deliver to troupe and website through the usual delivery plan.
Then the owner updates the worker and orchestrator skills (lines listed in the PR). Rollback is reverting the commit:
force-pushes go back to being unjudged by the guard and left to auto mode.
