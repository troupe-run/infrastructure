# Design

## Context

See proposal.md for why. Today, in `scripts/guard.py`:

- `_guard_dir(root)` is `git rev-parse --git-common-dir` plus `troupe-guard`. In a linked worktree that is the main
  checkout's `.git/troupe-guard/`, shared by every worktree of the repository.
- `grant_override` writes one pending override, `override.json`, there: rule, reason, `granted_by`, `granted_at`. A
  second grant overwrites the first, whichever worktree it was for.
- `consume_override` (through `first_refusal`) is called for each refusal by the git hooks (`pre-commit`,
  `commit-msg`, `pre-push`) and the Claude hook (edits and shell commands). If `override.json` names the refused rule,
  it deletes it and appends the record, with `used_at` and `allowed`, to `overrides.jsonl` beside it. It doesn't look
  at where the action happens. A record it can't parse raises.
- `edit_decision` refuses an edit under `.git/` inside the working tree (`guard-tamper`), but returns allow for any
  path outside the working tree, so in a linked worktree an Edit or Write of the shared `.git/` isn't refused. Shell
  commands that name `troupe-guard` are refused anywhere.
- `CHECK_TIMEOUT_SECONDS = 600.0` is the one definition of the commit check's limit, and `commit_checks` stops the
  check's process tree when it's reached.

## Goals / Non-Goals

**Goals:**

- An override can only let through an action in the worktree, and on the branch, it was granted for (#535).
- A full check that passes on a large change commits without an override (#536).
- What must stay the same (below) is tested, and those tests pass on the guard before this change.

**Non-Goals:**

- Scoping by anything finer than worktree and branch (a commit, a path, a time window). One action is already the
  limit on how much an override lets through.
- A per-repository or per-change limit (D5).
- Changing which rules are overridable, or how the CI check treats overrides (it never uses them).

## What must stay the same

Each item has a test that passes on `main` before the change (task 1.1), and still passes after it.

1. **The main checkout works as today.** A grant there writes `.git/troupe-guard/override.json`; the next refusal of
   that rule there is allowed once and logged to `.git/troupe-guard/overrides.jsonl`; the one after is refused.
2. **One rule's override doesn't unlock another**, and isn't used up by another's refusal.
3. **A grant needs a known, overridable rule, a reason and a git `user.email`**, and fails as today without them.
   `guard-tamper` and the CI-only rules still can't be granted.
4. **Agents still can't grant themselves one.** A shell command that runs the override command or names
   `troupe-guard`, and an edit under the working tree's `.git/`, are still refused under `guard-tamper`, and no
   pending override unlocks that.
5. **A local override never excuses anything on GitHub**: the CI entry uses none.
6. **The log keeps its fields and meanings**: `rule`, `reason`, `granted_by`, `granted_at`, `used_at`, `allowed`. It
   only gains fields.
7. **The Claude hook's overrides work as today within one worktree**: an `edit-branch-change` override lets one edit
   through, an `owner-only` override one command.
8. **The commit check is announced, streams its output, is stopped at its limit with a message naming the limit, and
   runs only what the staged paths need.** The limit is defined once.

## Decisions

### D1: The pending override lives in the worktree's own git directory

`grant_override` and `consume_override` read and write `override.json` under `git rev-parse --absolute-git-dir` plus
`troupe-guard`: `.git/troupe-guard/` in the main checkout (unchanged, item 1), and
`<main>/.git/worktrees/<name>/troupe-guard/` in a linked worktree. Another worktree never looks there, so it can't
use or use up the override, and two worktrees can each hold one at once.

Alternatives:

- *One shared `override.json` that records where it applies.* A grant for worktree B would still overwrite a pending
  one for A without saying so, and every worktree would read every grant.
- *A shared `pending/` directory with a file per worktree.* The same isolation with more naming to get right, and a
  removed worktree leaves its file behind. With D1, removing a worktree removes its pending override with it, and
  nothing is left that could use it.

### D2: An override records its worktree and branch, and both must match

The grant records `worktree` (the working tree's resolved top-level path) and `branch` (`current_branch`, which reads
the branch from a rebase in progress). `consume_override` uses the override only if both match the action's. D1
already keeps worktrees apart; the recorded values also catch the two ways one git directory can serve other work:

- a worktree removed and added again under the same name, for something else (the path or branch differs);
- a worktree switched to another branch (each worktree maps to one change).

A grant on a detached HEAD with no rebase in progress is refused ("check out the branch the override is for"): it has
no branch to record, and an override that applies to "no branch" would be one more state to get wrong.

Alternative: *branch only, in the shared directory.* Two worktrees can't have the same branch checked out, so it would
also separate them, but it's lost in the main checkout's history of switches, and keeps the shared-slot overwrite.

### D3: A pending override that doesn't match is refused and named, never skipped

Following "a malformed or ambiguous input is an error", a pending override for the refused rule that doesn't match
isn't quietly ignored:

- **Other branch or path:** the action is refused as usual, with a line added to the problem: the override for this
  rule was granted for branch `<b>` in `<path>`, so it wasn't used. It stays pending.
- **No `worktree` or `branch` recorded** (granted by the guard before this change): never used; the line says it
  doesn't say where it applies, and to grant it again from the worktree it's for. The guard doesn't delete it (it
  deletes nothing a person granted except by using it); a new grant replaces it.
- **Unreadable** (not JSON, or not an object): refused the same way, saying it couldn't be read, instead of the hook
  crashing.

A pending override for a different rule is left alone and not mentioned, as now (item 2).

### D4: The log stays shared, and gains `worktree` and `branch`

Each use is still appended to the common directory's `.git/troupe-guard/overrides.jsonl`, so the repository keeps one
log and a removed worktree loses none of it. The line keeps every field it has (item 6) and adds `worktree` and
`branch` from the record.

The grant message names the rule, the worktree and the branch:
`guard: override granted for 'commit-checks' (one action) on branch 'x' in /path/to/worktree. Recorded in <dir>.`

### D5: The commit check's limit is 1800 s, one constant for every repository

Owner decision, 2026-12-08 (#536): `CHECK_TIMEOUT_SECONDS` goes from 600 s to 1800 s.

The data:

- troupe's full check passes locally in about 7 minutes usually (troupe#587). On #650's 109-file change it passed in
  513 s on one run, and needed 727 s for the tests alone on another (so more than 12 minutes in all), after being
  stopped twice at 600 s on a quiet machine (1-minute load about 8).
- This repository's full check takes 2-3 minutes (`docs/development-workflow.md`).
- On CI, troupe's full-check legs on main took 573-1244 s on macOS and 440-713 s on Ubuntu (the last 8 runs of
  `ci.yml`, 2026-12-08); CI runners are slower than the owner's machine, so these are an upper sign, not the target.

30 minutes is more than twice the longest passing local check seen. A check that really hangs is still stopped, 20
minutes later than today. Commits that run a check already run in the background (Claude Code stops a foreground
command after 600 s, #459), so the cost of a hang is waiting, not a lost session.

Rejected:

- **B: a per-repository limit in `scripts/check-paths.toml`, defaulting to 600 s.** More precise, but it's a setting a
  branch's own commit can raise for itself, and #536 wouldn't be fixed in troupe until troupe's own pull request set
  it.
- **C: a limit that scales with the size of the change.** Hard to predict, and #650's long run came from its tests,
  not the count of files: a small change to a widely read module can run the same tests.

### D6: The timeout refusal says what to do when the check passes but needs longer

The problem stays "the check was still running after 1800s, so it was stopped." The fix becomes: run
`uv run <command>` on its own to see what is slow or stuck, then commit again; if it passes on its own but takes
longer than the limit, raise an issue in troupe-run/infrastructure to change `CHECK_TIMEOUT_SECONDS`, rather than
asking for an override. That keeps a passing check from being the reason for an override, which is how #535's came to
exist.

### D7: An edit into the repository's git directory is refused from any worktree

`edit_decision` refuses (`guard-tamper`) an edit whose resolved target is inside the resolved
`git rev-parse --git-common-dir` and outside the working tree, before its "outside the working tree is allowed"
return. The common directory contains every linked worktree's git directory (`worktrees/<name>/`), so this covers the
D1 location and the shared log. The existing refusal of `.git/` inside the working tree stays (item 4), with the same
message.

Both "inside" tests compare the ancestors as files (`os.path.samefile`) when the text doesn't match, and the `.git`
part is matched in any case: on macOS's default case-insensitive volume, `.GIT/config` is `.git/config`, and a text
comparison would let it through (found in review). A working tree that lies inside the common directory (a bare
repository's worktrees) is still edited as a working tree, so only its git files are refused. A root that isn't a git
repository has no git directory to protect, so the rule is skipped there rather than raising.

### D9: The git hooks judge the worktree git runs them in

`main` took the repository root from `CLAUDE_PROJECT_DIR`, falling back to the working directory, for every entry. For
`pre-commit`, `commit-msg` and `pre-push` it now takes the working directory only: git runs a hook at the top of the
worktree being committed or pushed. Otherwise a hook whose environment names another worktree in `CLAUDE_PROJECT_DIR`
(a commit made with `git -C <other worktree>`) judged, and used the override of, the wrong worktree: the one route by
which an override could still let through an action in another worktree (found in review). Claude Code doesn't export
the variable to the Bash tool's commands today, so this is defence, not a fix of something seen. The Claude hooks keep
their sources (the payload's `cwd`, and `CLAUDE_PROJECT_DIR` for the session start). The `override` entry takes the
working directory too: a grant is for the worktree the person is in, even in a terminal that has the variable set for
another one.

### D10: Smaller cases from review

- Two hooks at once can both read one pending override; only the one whose delete succeeds uses it, and the other is
  refused as if none were pending.
- A record with a `worktree` or `branch` missing or empty gets D3's "doesn't say where it applies" note; one with a
  value of the wrong type gets "couldn't be read".
- A grant on a branch with no commits yet is refused with the detached-HEAD message, which now says so: the guard
  can't read that branch the way it reads it for every other rule.

### D11: An edit naming the override directory is refused anywhere

The Claude hook refuses an Edit or Write (`guard-tamper`) whose path, as written or resolved, has the override
directory as a part, in any case and any repository, before it looks the repository up. The shell rule already
refuses the word anywhere. Two routes to the override files went round D7 (found in review): an edit made from a
working directory inside a `.git` directory, where git finds no work tree so the hook allowed everything, and an edit
of another repository's override files, whose git directory isn't this one's.

In a bare repository with its worktrees inside it (`repo.git/<branch>`), an edit from one worktree into a sibling's
working tree is outside this one, as before, and allowed; the git files around them are still refused (found in
review). Accepted, as rare and failing safe: a directory in a working tree named `.GIT` is refused on a
case-sensitive volume too.

### D12: The override rules are their own capability, `guard-overrides`

Owner decision, 2026-12-08: archiving the first version of this change into `development-workflow` grew that spec to
107,126 bytes, past its size ceiling of 103,424 in `quality-gates.toml`. So "Overrides are granted by a person and
recorded" moves to a new `guard-overrides` spec, with this change's three new override requirements beside it, and
`development-workflow` drops under its ceiling with no change to it: a step toward the split in #353, as #503 moved the
pull-request requirements. Raising the ceiling was the alternative, rejected because it moves the file further from
the split.

### D8: Testing against the old behaviour

Task 1 comes before any change to `scripts/guard.py`: the tests for "what must stay the same" are written (or found
among the existing ones) and run against the unchanged guard, and must pass there; the tests for the new behaviour are
written and must fail there, each for the reason it names. Then the guard changes and every test must pass. Most of
the items already have a test in `test_guard_overrides.py`, `test_guard_claude.py`, `test_guard_gh.py`,
`test_guard_push_and_ci.py` and `test_guard_commit_rules.py`; task 1.1 lists which test covers each, and adds one for
item 6 (the log's existing fields), which no test checks in full today.

Two-worktree tests use `git worktree add` on the test's own temporary repository, so both worktrees share a real
common directory.

## Risks / Trade-offs

- [A pending override granted before delivery stops working] → It's refused with a message saying to grant it again
  (D3). Overrides are rare and used within minutes, and the owner is told in the PR.
- [The owner grants from the main checkout for work in a worktree] → It doesn't apply there; the refusal in the
  worktree shows no override line (none pending there), and the docs say to grant from the worktree the action is in.
  The grant message names the worktree, so a grant in the wrong place is visible at once.
- [A hung check now holds a commit for 30 minutes] → Stopped all the same; the message says what to do (D6).
- [Edits into the git directory for real reasons] → Agents don't edit git's files directly; git commands do that, as
  the existing refusal already says.

## Migration Plan

`scripts/guard.py` reaches troupe, website and claude-plugins by delivery, after the owner approves the plan. Nothing
to migrate: an old `override.json` in the shared directory is refused when found (D3) and replaced by the next grant.
Rollback is reverting the commit and delivering again.
