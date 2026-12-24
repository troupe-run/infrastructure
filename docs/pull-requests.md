# From pull request to merge

This is the part of the development workflow from an open pull request to its merge: working on the pull request,
linking the issues it waits on, the gates a merge passes, auto-merge, and the probe pull request that is never
merged. The guard's rules, Claude's review and the rest of the workflow are in
[development-workflow.md](development-workflow.md).

## Working on a pull request

**Review fixes: fold or stack.** Pull requests merge by rebase, so every commit reaches the release notes. After a
review, give each fix its honest Conventional Commit type first. A fix that would add a `feat`, `fix`, `perf` or
`revert` line for unreleased work is **folded** into the commit that introduced the code. A fix that's really a test,
doc or refactor goes **on top** with that type (`test:`, `docs:`, `refactor:`), since those types are hidden from the
notes. Never relabel a fix as `chore:` to hide it. Folding rewrites the branch: the worker pushes it with the lease push
in ["What the guard grants"](development-workflow.md#what-the-guard-grants), taking the full SHA from `git rev-parse
origin/<branch>` after a fetch, never typing it. A long-iterated pull request is reshaped into one commit per real
feature before it's marked ready. Its final tree must be identical to the reviewed head, and each commit passes the
guard on its own (owner, 2026-12-01: squash merges declined).

**The archive goes in the last commit** (spec: pull-requests; owner, 2026-12-16, #592). Once the review of the last
push leaves no must-fix or decision open, run `/openspec-archive-change`, stage the moved change and the synced
specs, fold them into the last implementation commit with `git commit -s --amend --no-edit`, and lease-push. There's
no commit of its own for the archive. That push is reviewed like any other. When its review is clean, mark the
pull request ready. A finding on it is fixed in the commit it belongs to (`git commit -s --fixup=<sha>`, then
`GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash --signoff <base>`), and the archive stays in the last commit. The
amend's pre-commit check runs only what the archive needs, because the commit under it was checked
([commit-checks.md](commit-checks.md)). Archiving before marking ready means CI, which skips a draft, tests the
pull request once. A task that can only be ticked from CI's result after it's ready, such as a plan in
infrastructure, is met first where it can be (the owner runs the plan locally). Otherwise the archive is amended
in after that run, and CI tests only what the archive changed (spec: ci-paths).

**Sign-off on every commit.** Where `DCO` is a required check (troupe, infrastructure), every commit carries a
`Signed-off-by:` trailer, even when it's signed: the merge queue rebuilds commits unsigned, so a signed-commit
exemption doesn't hold in the merge group, and the entry becomes unmergeable (troupe #328). Before asking for a queue,
check that
`gh pr view <n> --json commits -q '[.commits[]|select((.messageBody|test("Signed-off-by:"))|not)|.oid[:7]]'` is
empty. Fix a branch with `git rebase --signoff origin/main` and the lease push. Let git add the trailer
(`git commit -s`); never type a sign-off, name or email by hand: a hand-typed one put a private address in a public
commit (troupe #545, 2026-11-28).

**A re-run tests a stale merge commit.** After `main` moves, re-running a pull request's run reuses its old merge
commit, and closing and reopening doesn't always rebuild it (troupe #505). Read the run's own "HEAD is now at … Merge
… into …" line. A fresh push is the reliable way to get a new merge commit.

**Bypassing the queue.** When the owner merges a pull request by bypassing the merge queue, the queue's run, which
tests the merge on top of `main`, doesn't happen. So before asking for a bypass, the worker rebases the pull request
onto the current `main`, runs the full check on that head, and waits for CI to pass on it. CI still running, or red,
on the rebased head means it isn't ready. The request to the owner says all three are done.

**Waiting on GitHub.** Wait for a review, a push, a merge or CI with
`gh event listen --resource <pull request URL> --event <type>` rather than polling. The guard runs from the
worktree's own `scripts/guard.py`, so a branch from before the change that allows it (63161f75 here; troupe's delivery
cfffcde9) refuses it: `git merge-base --is-ancestor <commit> HEAD` fails there. On such a branch, poll every 60 to 90
seconds (several sessions share one account's quota), and don't rebase only to get the newer guard.

**Agents working in parallel.** Each change is worked by one session in its own git worktree, on the branch named
after the change. A session never removes the worktree it runs in, or its branch, even after the merge: it reports
that the worktree is ready to remove, and the orchestrating session removes it once nothing is using it. In troupe,
a full `scripts/check.py`, a commit (whose hook may run the full check) or a local mutation run is heavy, and the
machine is shared: only one runs at a time across troupe's worktrees, holding the **full-check slot**, which the
orchestrating session grants while the 1-minute load is under 40, and the holder keeps it until its commit lands.
A flaky-test hunt in troupe runs only with `scripts/flake_hunt.py`, under the slot, never with load made
by hand; its limits are in troupe's
[flake-hunt.md](https://github.com/troupe-run/troupe/blob/main/contributing/flake-hunt.md). This repository's checks
don't need the slot.

## Linking issues

**A blocker in another repository is linked by its issue URL** (#503). Run, from any session (worker or
orchestrator; owner, 2026-12-06):

```sh
gh issue edit <n> -R troupe-run/<repo> --add-blocked-by https://github.com/troupe-run/<other>/issues/<m>
gh issue edit <n> -R troupe-run/<repo> --remove-blocked-by https://github.com/troupe-run/<other>/issues/<m>
```

Within one repository, the number alone works (`--add-blocked-by <m>`). gh refuses the short form
`troupe-run/<other>#<m>` ("invalid issue format"). The blocker must be an issue: a pull request fails with "Could not
resolve to an Issue with the number of <m>" whether its URL says `/pull/` or `/issues/`, so link the issue the pull
request closes. Check the link with `gh api repos/troupe-run/<repo>/issues/<n>/dependencies/blocked_by --jq
'.[].html_url'`. The REST write to that endpoint (`gh api -X POST .../dependencies/blocked_by`) isn't the route: the
guard refuses it, and its fix names the `gh issue edit` command, which does the same thing (probed with gh 2.106.1,
2026-12-06). The `blocked-by` check (see [the rules](development-workflow.md#rules)) reads these links before a pull
request can merge.

## The merge gates

Besides its linters and tests, every governed repository's check runs four gates, decided in #321 and #271 and
specified in the `quality-gates` spec. Their measures are `scripts/quality_gates.py` (with the audit in
`scripts/quality_audit.py`), delivered from here with the guard's files, so every governed repository
measures alike. Their thresholds are each repository's own, in `quality-gates.toml` at its root, which isn't delivered
and is read strictly: a misspelt key or a missing file fails the check rather than switching a gate off.

| Gate | What fails | Where it runs |
|---|---|---|
| complexity | a function the change adds or edits whose cyclomatic complexity (lizard) is above `[complexity] block_above` and is new or higher than before | every check, local and CI |
| size | a file the change adds or changes that is above `[size] block_above` bytes (or its own ceiling in `[size.allow]`) and is new or larger than before; above `warn_above` it's only noted | every check, local and CI, where `[size]` is declared |
| coverage | a package whose branch coverage is below its `baseline` by more than `tolerance`, or below `floor` with no baseline; a source file in no package | CI's coverage leg only, in the repositories that get coverage and mutation testing |
| audit | a changed lock file with an advisory whose severity is in `[audit] block` (or unknown) and that has a fix | CI's coverage leg only |

- **Complexity** judges the work against where it left `origin/main` locally (staged, unstaged and new files
  included), or the base CI names. Existing complex functions can be edited, but not made more complex: split them
  first. Tests and generated code are excluded in each repository's config.
- **Size** keeps each file short enough for a review to read whole: Claude's review reads every changed file, and one
  Read holds about 25,000 tokens (#271). The owner set the limits on 2026-11-19: noted above 32 KiB, blocked above
  48 KiB. A file already over the limit is listed in `[size.allow]` with its own ceiling, its size then plus 16 KiB,
  and has an issue to split it; an entry for a file that's back under the limit fails the check, so the list only
  shrinks. Fixtures, archived changes, lock files and binary files aren't measured, and CRLF counts as LF. The fix
  when it fails: split the file. `[size]` is optional until troupe and website declare it.
- **Delivered files are left out by the gates themselves.** The complexity, size and coverage gates read the
  repository's `.github/guard-delivery.json` and skip the files it names, which are measured here, at their source
  (#333); the audit works from lock files and doesn't read it. A repository writes no pattern for them in
  `quality-gates.toml` or its coverage settings. A list that can't be read fails the gate rather than counting as
  empty.
- **Coverage applies only to the repositories that get mutation testing too**: those `scripts/mutation.json`'s
  `repositories` names (owner, 2026-11-18, #332; see [Mutation testing](mutation-testing.md)). Only
  they declare `[coverage]`; the rest leave it out, and their coverage leg says coverage isn't measured there. Today
  that's troupe alone, so this repository has no `[coverage]`, and a test fails if its table and the list disagree.
- **Coverage is never measured locally**, not even on request (owner, 2026-11-18). CI's coverage leg sets
  `QUALITY_GATES_LEG=true`, and `check.py` refuses that variable outside GitHub Actions. Here the leg is the `check`
  job, on Linux with Python 3.15, which runs the audit. Where coverage is measured, the leg prints every package's
  measurement against its baseline. When a package has risen, the check says so; raise its `baseline` by hand in a
  pull request. A baseline never moves by itself, and lowering one shows in the diff.
- **The audit** runs only when a lock file changed. Severity comes from OSV (pip-audit doesn't give it) or npm. A
  network failure fails the leg rather than passing it. Everything else, any severity, with or without a fix, goes in
  the weekly "Dependency advisories" issue (`.github/workflows/dependency-report.yml`), which is opened, updated and
  closed by itself, and put on the board.

## Auto-merge

A pull request that passes the safe-PR rule, decided in #319, is queued for merge without the owner, by the
`troupe-run-merge` App. The rule is specified in the `auto-merge` spec, its Dependabot path in
`auto-merge-dependabot`, and `.github/workflows/auto-merge.yml` runs it here, on `main` only, for every governed
repository. It never runs a pull request's code. Claude sessions still can't merge (`owner-only`).

**What qualifies.** Every one of these must hold:
- the pull request isn't a draft or from a fork, and has no `hold` label;
- every required check is green on its head, in its workflow's newest run;
- Claude's review of the head read everything (coverage `complete`, not just the floor);
- no conversation is open;
- every commit is a person's, and signed off where the repository's main rules require DCO (website's don't);
- its head was pushed by its author (a check that the org's own automation re-ran, such as rerun-capacity, doesn't
  count as anyone's push; a re-run by anyone else does);
- its change is archived;
- it closes no Decision, no `needs:owner` issue and no blocked issue;
- it changes nothing protected;
- it's within the limits.

The protected list and the limits are in `auto-merge.toml`: 800 changed code lines and 1,600 test lines (#651), 30
files (tests included), a cyclomatic complexity of 15 for any function it adds or makes more complex, and a total rise of 40. A
refactor that lowers complexity, or an edit that adds no branching, never counts. The counts leave out data and prose
by kind, never by folder alone: fixtures' JSON and other data, Markdown, `openspec/`'s YAML, and a lock file or
OpenTofu's state beside the file that owns it (#649, #650). Code counts wherever it is. The protected list covers:
- `.github/`, the guard and every delivered file;
- what steers Claude's review of later pull requests: every `.gitattributes`, whose `generated-by` marks make the
  review treat a file as data, and each path the review restores from the base before it starts (`CLAUDE.md`,
  `CLAUDE.local.md`, `.claude/`, `.husky/`, `.mcp.json`, `.claude.json`, `.gitmodules`, `.ripgreprc`; #603);
- the merge gates' config and release configuration;
- what defines green: `scripts/check.py`, `scripts/check-paths.toml`, and the root `pyproject.toml` and `package.json`;
- in this repository, `tofu/`, `oob/`, the delivered OpenSpec skills (`.agents/skills/`) and every script but its
  tests and five inert files, the rule's own included
  (a new script is protected until it's listed; each file's reason is in [protected-scripts.md](protected-scripts.md),
  #587);
- in troupe, credential and masking code;
- deleting a component (a `pyproject.toml`, a `package.json` or a spec).

**Dependabot's updates** (#447) take their own path, chosen from the author's account, where three conditions above
are swapped: a person's commits, the author's push and the review become Dependabot's GitHub-signed commits, runs it
started, and a diff of only manifests, lockfiles and workflows, each manifest only in named versions (a root one is
then not protected) and each workflow only in named actions' `uses:` pins (it's then not protected by `.github/`,
unless it's delivered). Minor and patch updates qualify, by lockfile versions or an action's pins (0.42 to 0.43 is
minor), and each new SHA pin must be the commit its version's tag names (#588). Majors, any other workflow change,
release-please and other bots stay manual. Settings: `[dependabot]` in `auto-merge.toml`.

**The switch.** Each repository's variable `AUTO_MERGE` is `off`, `dry-run` or `on`. Unset is `off`, and any other
value is an error that does nothing. It's `on` in each, since the dry-run week ended (owner, 2026-11-28, #320;
claude-plugins from #494). OpenTofu sets it, so a change is a plan the owner approves. Setting it to `off` on GitHub
is the break-glass.

**When it runs.** Each run judges every open pull request in the four repositories. It runs when an event could
change a verdict: CI, `guard` or the review passing or failing on a pull request or a push, a merge-queue run that
doesn't pass or skip (that's how a drop reaches it), and `hold` being added or removed. A label change reaches it as
the run of `hold-label.yml` ("hold label"), which succeeds only for `hold` and has no permissions or secrets: GitHub
blocks `pull_request_target` on public repositories without an Actions event policy (#595). A cancelled or skipped
run, a merge-queue run that passed and any other label start no job (#590). DCO's check finishing after CI starts it
too, as DCO's check suite completing, here and through each dispatcher. It also runs on a 15-minute schedule, which is
best-effort: GitHub starts this org's schedules hours late, a few times a day
([scheduled-workflows.md](scheduled-workflows.md)). Resolving a conversation starts nothing (#667). That pull request
waits for the next event in any of the four repositories, usually minutes but hours when all four are quiet. To judge at
once: `gh workflow run auto-merge.yml -R troupe-run/infrastructure --ref main`.

**What you see.**
- **Queued:** the `auto-merged` label, and one comment from `troupe-run-merge[bot]` listing what each condition saw.
  When the queue merges it, the issues its `Closes #n` names close, as for a pull request the owner queues: the queue
  merges as the App, which can close issues for that reason (spec: merge-credentials; #550).
- **Dry-run:** one "would have queued" comment per head, with no label.
- **Re-queued after a drop that isn't its fault:** one comment from `troupe-run-merge[bot]` per head, updated on each
  drop, with a row per drop: its cause and what the App did. That's re-queued (such as 1 of 4 for no runner, or 1 of
  2 for a flaky leg), the cause's limit reached, or GitHub refused. When it didn't re-queue, the comment gives
  `gh pr merge <n> -R <repo> --auto --rebase`.
- **Not qualifying:** nothing is posted on the pull request. The workflow run's summary names the first condition
  that failed.

**What stops it.**
- **`hold`:** adding it to a pull request keeps it out of the queue, and takes it out if the App queued it. Anyone may
  add it. Only the owner removes it (`owner-only`).
- **A new push:** it leaves the queue.
- **The merge group's checks:** `guard`'s `blocked-by` among them.
- **Once per head:** the App never queues the same head twice. If the owner, or a failed group, takes it out of the
  queue, re-queueing that head is the owner's. A queueing GitHub refuses doesn't count: the comment says why, and the
  next run retries (#491). A drop that isn't the pull request's fault is the exception (below).

**A drop that isn't the pull request's fault is re-queued.** When the merge queue drops a pull request for failed
checks, the App judges every run of the dropped merge group itself, on its next run (#537, #584). It queues the same
head again when each job that didn't pass is one of these:

- **No runner:** the job never got a GitHub-hosted runner, by `runner_capacity.py`'s rule, or it's a check that
  failed because of such a job. At once up to 4 times per head, then once an hour, until a day after the head's
  first re-queue. In between, the App waits, and writes nothing. GitHub sometimes gives that check the legs' result
  `abandoned`, which its docs don't list. The check says that means a leg never got a runner. It fails on any other
  result GitHub isn't known to report, and names it. `runner_capacity.py` holds the known results and what each
  means.
- **A flaky leg:** a matrix leg ran and failed in the group, but the same-named job passed in the newest run of
  that workflow on the pull request's own head (which must have finished), and another leg of its job passed in the
  group. Its aggregate (such as `check`) counts with it. At most 2 times per head, since a failure caused by the pull
  request and the new main together can look like this.

Any other failure stops it, as does a failed check that isn't a workflow's job (DCO) or a drop for a conflict. A group
with a flaky leg counts toward the flaky limit. It re-queues whoever queued it, the owner or the App, but only the
exact head that was queued: nothing force-pushed since, and the pull request's commits and changes the same as the
group's. Changes are compared by their added and removed lines, so main moving the lines around them doesn't matter.
Never one with `hold`, a draft, or a conflict. It follows `AUTO_MERGE`: in dry-run it says it would have. Past a
limit (for no runner, past the day of hourly re-queues), or when GitHub refuses, re-queueing is the owner's, and the
safe-PR rule doesn't queue that head either. A new push starts the count again.

**Queueing by hand arms rebase, never squash.** `main` allows only rebase merges. Auto-merge armed as a squash
(GitHub's UI default; `gh pr merge` or the merge button on a pull request blocked by an open conversation; sometimes
`gh pr merge --auto --rebase` itself, which then prints "The merge strategy for main is set by the merge queue") shows
`mergeStateStatus: CLEAN` but never joins the queue, and nothing says why (#234, #420). Check with `gh api graphql` for
`pullRequest { isInMergeQueue autoMergeRequest { mergeMethod } }`. The owner fixes it with
`gh pr merge <n> -R <repo> --disable-auto`, then the GraphQL mutation
`enablePullRequestAutoMerge(input:{pullRequestId:"<node id>", mergeMethod:REBASE})`, or "Merge when ready" in the
UI. With every check green that queues it straight away, and a reply of `autoMergeRequest: null` is fine. Check
`isInMergeQueue` after every queueing by hand. Both commands are the owner's (`owner-only`).

## A probe pull request

A probe pull request runs diagnostics in a governed repository's own CI, to reproduce a failure CI can show but a
local machine can't, such as a test that fails only on Windows. It's never merged. CI runs no legs on a draft
(spec: ci-checks), so a probe is marked ready at once, and that is its one exception to "marked ready once its review
is clean" (see [Claude's review](development-workflow.md#claudes-review)): nothing in it is meant to land (owner,
2026-12-13, #559; spec: pull-requests, "A probe pull request is marked ready at once and never merged").

- **Its branch and change.** A branch `probe-<topic>` with an OpenSpec change of the same name, so
  `commit-branch-change` accepts its commits like any other change's. The change's proposal says it's a probe, never
  to merge, and which change and issues it serves. It may be built on the commits of the change it serves, so one run
  shows the old behaviour and the fix. The change is never archived: it goes with the branch.
- **The owner opens it.** Its description says it's a probe, never to merge, and closes no issue, so `pr-closes-issue`
  refuses an agent's `gh pr create`. The owner opens it, as a draft. Its `guard` check then fails on
  `pr-closes-issue` too, which is expected: that red required check is one reason it can't merge.
- **What the agent then does:** pushes to the branch, marks it ready (`gh pr ready <n>`) so the legs run, and reads
  the run. It records what the run showed in the served change's artifacts (its design or tasks) and in a comment on
  the pull request.
- **How it ends.** Once its results are read, the agent closes it unmerged (`gh pr close <n>`) and deletes its branch
  (`git push origin --delete probe-<topic>`). That's a narrow exception, only for a probe the owner opened: every
  other pull request's close and branch's delete stays the owner's (owner, 2026-12-14, #559).
- **It never merges or joins the queue.** The owner doesn't queue it, and auto-merge can't qualify it: its `guard`
  check is red, and its change isn't archived.

Why not another route:

- **A [throwaway repository](development-workflow.md#throwaway-repositories)** tests GitHub's behaviour, not a
  product's tests on its own CI.
- **`gh workflow run`** is allowed (a permission prompt still asks), but has nothing to run: troupe's CI has no
  `workflow_dispatch` trigger, and adding one changes `.github/`, a protected path (see [Auto-merge](#auto-merge)). A
  probe runs the same legs as a real pull request, which is what reproduces a failure only CI shows.

Worked example: [troupe#782](https://github.com/troupe-run/troupe/pull/782), `probe-queue-flakes`, for the
`fix-queue-flakes` change (troupe #775, #777, #779, #780, #781). It had its own OpenSpec change, `probe-queue-flakes`,
and was built on fix-queue-flakes' commits, so one run repeated the old and the fixed tests with diagnostics on
Windows. The owner opened it, it was marked ready at once, its `guard` check failed on `pr-closes-issue` as expected,
and the counts went into fix-queue-flakes' design (D1, D2, D4) and a comment on the pull request. It was closed
unmerged on 2026-12-13 and its branch deleted.
