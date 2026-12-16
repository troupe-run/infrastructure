# Design

## Context

Each change is archived today in a commit of its own, pushed after the review is clean. That push is reviewed again,
and in troupe and claude-plugins its commit runs a full check and takes a slot turn. The owner chose (2026-12-16) to
amend the archive into the last implementation commit once the review is clean. That push is still reviewed, but a
push whose only difference from the last checked head is the archive must not run the full set again, locally or in
a pull request's CI. The merge queue still runs everything.

What exists:
- **Locally**, `commit_checks` scopes a commit by `git diff --cached` against HEAD, through
  `scripts/check-paths.toml`. During `git commit --amend`, HEAD is still the commit being amended, so an archive-only
  amend already stages only `openspec/` paths. In every repository those paths are a scope that runs gates and no
  tests (infrastructure and troupe `openspec`, website `planning`). claude-plugins has no scopes. What's missing is
  any check that HEAD's own tree was checked: a rebase replays commits without the hook.
- **In a pull request's CI**, every repository's `ci.yml` runs nothing on a draft. On `ready_for_review` and each
  later `synchronize`, `changes` scopes by `git diff BASE...HEAD`, the pull request's whole diff. So an archive
  amended in before the pull request is marked ready costs no CI run, but one amended in after it re-runs
  everything the pull request touches.

## Goals / Non-Goals

**Goals:**
- The workflow puts the archive in the last implementation commit, before marking ready.
- A local commit scopes by staged paths only when HEAD's tree is known checked, and runs the full check otherwise.
- A ready pull request's OpenSpec-only push, from a head that passed CI, runs only what that push changed.
- The guard's archive rules (`archive-incomplete`, `openspec-strict`, `capability-label`) stay as they are.

**Non-Goals:**
- The pull request plan (`tofu-pr-plan.yml`). Its "does it need a plan?" reads the whole pull request, so an archive
  push to a ready pull request that touches `tofu/` plans again. The workflow's order (archive, then mark ready) is
  what avoids that, as the README already says for infrastructure.
- The delivery preview jobs, whose answer comes from contents rather than paths, and the guard check (`guard.yml`),
  which is light and runs on every push.
- troupe's and website's `ci.yml` (D6).

## Decisions

### D1: The archive is amended into the last commit, before marking ready

Once the review of the last push leaves nothing open, the agent runs `/openspec-archive-change`, stages the moved
change and the synced specs, runs `git commit --amend` (signed off, as every commit), and lease-pushes. When the
review of that push is clean, it marks the pull request ready. A finding on that push is fixed in the commit it
belongs to: `git commit --fixup=<sha>` then `git rebase --autosquash` with a non-interactive sequence editor. The
archive stays in the last commit. The docs say this in `docs/pull-requests.md` ("Working on a pull request"), with a
line in development-workflow.md's "Claude's review", in CLAUDE.md steps 5 and 6, in config.yaml's "Before
archiving" bullet, and in the README's "Ask for one plan approval". The guard's SessionStart
hint changes from "-> archive on the branch -> merge" to "-> archive in the last commit, then mark ready -> merge".

A task whose evidence comes from CI after the pull request is ready, such as a plan, can't be ticked before the
archive. `archive-incomplete` refuses that, and the existing practice holds: get that evidence first, by asking the
owner to run the plan locally in infrastructure. When that's impossible, the archive goes in after CI, and D4 keeps
that push from running everything again.

Alternative: archive in the last commit before the first review push (option A, which the owner declined). That
would save the review round, but the "act on the review's findings" task couldn't be ticked before the archive.

### D2: A checked-tree record, read before scoping

`commit_checks` scopes by staged paths only when HEAD is trusted:
- HEAD's tree (`git rev-parse HEAD^{tree}`) is a line in the record, or
- HEAD is an ancestor of `origin/main` (`git merge-base --is-ancestor HEAD origin/main`). The queue and CI passed
  every commit on main, and this covers the first commit on a new branch.

Otherwise it runs the full check, and says why ("HEAD's tree isn't known checked, so the full check runs"). That
covers no HEAD (the first commit), a missing or unreadable record, a line that isn't a 40- or 64-hex object name, and
a git command that fails. After a check passes, or is skipped because every path is skipped, it appends the index's
tree (`git write-tree`, which only writes tree objects git already would) to the record. By induction a scoped pass
also means the whole tree is checked: HEAD was trusted, and the scope covered everything that changed since.

The record is `guard-checked-trees` in `git rev-parse --git-common-dir`. It's shared by the clone's worktrees,
since a tree is the same object in each, and it lives outside the working tree, so no commit carries it and no
staged path names it. It isn't named after the override directory (`troupe-guard`). Each write appends one line with
a single `write`. When it passes 1,000 lines it's rewritten to the last 500, through a temporary file and
`os.replace`, so a reader never sees a half-written file. The guard isn't a security boundary (#47): editing the
record by hand only weakens one's own local check, and CI and the queue still run.

### D3: Trees, not commits

Recording trees rather than commit SHAs keeps the common flows trusted:
- `git commit --amend` that folds a fix into the last commit runs the hook, which records the new tree.
- `git commit --fixup` records its tree. A following `git rebase --autosquash` onto the same base produces a HEAD
  with that same tree, so the next commit (the archive amend) is still scoped.
- A rebase onto a newer `main` produces a tree no hook checked, so the next commit runs the full check, as point 3 of
  the owner's decision asks.

### D4: `scripts/ci_paths.py` chooses the diff CI scopes by

A new standard-library script, run by `changes` in place of the bare `git diff`, prints the paths to scope by, one
per line:

```
uv run --no-config --no-project --python 3.14 scripts/ci_paths.py \
  --repository "$GITHUB_REPOSITORY" --workflow ci.yml --job check \
  --action "$ACTION" --base "$BASE" --head "$HEAD" --before "$BEFORE" > "$RUNNER_TEMP/paths"
```

It prints the diff from `--before` (`git diff --name-only --no-renames BEFORE HEAD`) only when all of these hold:
1. `--action` is `synchronize` and `--before` is a commit object the checkout has, fetched by SHA when it isn't.
2. That diff is non-empty and every path is under `openspec/`, the old path of a move included (`--no-renames`).
3. `git merge-base BASE BEFORE` equals `git merge-base BASE HEAD`, so the push didn't rebase.
4. CI's workflow has a successful `pull_request` run on `BEFORE` (`GET /repos/{repo}/actions/workflows/{workflow}/runs`,
   `head_sha`, `event=pull_request`, `status=success`) whose job named `--job` concluded `success`. A draft's run
   also concludes `success`, with `check` skipped, so requiring the job to have run is what tells them apart. A
   repository that skips `check` on an OpenSpec-only change falls back to the whole diff, which is safe.

Otherwise it prints the whole diff (`git diff --name-only --no-renames BASE...HEAD`), today's input. Either way it
writes a `::notice::` saying which diff it used and why. It reads with `GH_TOKEN` through `gh api`, as
`queue_passed.py` does, with a 30-second timeout on each git and gh call, and treats any failure as "condition not
met", with a `::warning::` when a read failed. It exits non-zero only if it can't list even the
whole diff. `changes` then fails, and the jobs after it run everything, as a failed `changes` does today.

`check-scope` and `guard_tests_needed.py` read its output unchanged. For an archive push here that means
`--scope openspec`, which runs the gates, including the size gate on the synced specs (#547), and no tests, plus
`guard=false`. So `check` passes scoped and `guard tests` passes with its legs skipped. The required checks report as
they do for any scoped run.

It's delivered because every repository's CI should decide this the same way. It joins `guard_files`, and
`guard_tests_needed.py`'s `DEPENDS_ON`, whose test fails when a delivered file isn't covered.

Alternative: a `guard.py` subcommand. That was rejected to keep guard.py's change small while #591 and #593 change it
too. A separate file is also what runner_capacity.py and quality_audit.py did.

### D5: This repository's `ci.yml`

The `paths` step passes `github.event.action`, `github.event.before`, and the pull request's base and head SHAs to
`ci_paths.py`, and pipes its output to `check-scope` and `guard_tests_needed.py` as now. It already has
`actions: read` and `fetch-depth: 0`. The draft step, the push-to-main step and the merge group are unchanged.

### D6: Other repositories follow by issue

troupe's and website's `ci.yml` are their own, not delivered. Each gets an issue, on the board, to call the
delivered `scripts/ci_paths.py` once this change's delivery lands, with `--job` naming its own required check job
(troupe `check`, website `test`). claude-plugins gets none, since its full check takes seconds and it has no scopes.

### D7: Split rather than raise the size caps

`docs/development-workflow.md` is 43 bytes under its cap, and archiving this change into the development-workflow
spec would put that spec over its cap, and ci-apply over the 48 KiB block. The owner's standing rule is to split
rather than raise a cap (#577, #503). So:
- "What a commit runs" and "A scope is a test tag" (about 9.4 KB, with no inbound anchors) move to a new
  `docs/commit-checks.md`, which also takes the checked-tree record and `ci_paths.py`. development-workflow.md keeps
  a pointer. This is part of #354's split.
- The new requirements go in two new capabilities, `commit-checks` and `ci-paths`, and the archive order goes in
  `pull-requests`, which is about 19 KB.
- `scripts/guard.py` is the exception. Even compacted, the guard change takes it to 257,182 bytes, over its 256,000
  ceiling. The owner chose (2026-12-16) to raise that ceiling to 258,048, the new size rounded up to the next KiB.
  The split stays on #350, scheduled next as its own change, before #591 and #593.

## Risks / Trade-offs

- **[A rebase now costs a full check on the next commit]** → That's intended: it's the case where the old scoping
  trusted an unchecked tree. Autosquash onto the same base keeps the tree, so folding review fixes isn't affected.
- **[`before` is unreachable after a force-push]** → `ci_paths.py` fetches it by SHA. If that fails, it uses the
  whole diff.
- **[A previous head's pass was itself scoped]** → By induction, each scoped pass covered what changed since a head
  that passed. The merge queue tests the final commit in full anyway.
- **[main moved without the pull request rebasing]** → The merge base is unchanged, so the OpenSpec-only push is
  scoped. CI on that push tests its own merge with the newer main for what changed, as any scoped run does. The queue
  tests the real merge.

## Migration Plan

1. Merge. The plan delivers the changed `scripts/guard.py` and the new `scripts/ci_paths.py` to troupe, website and
   claude-plugins: one delivery commit per target, naming both files. The owner approves the plan's apply.
2. troupe's and website's follow-up issues wire `ci_paths.py` into their `ci.yml`.
3. Rollback: revert the commit here and apply. The delivery restores the old guard.py and removes ci_paths.py from
   each target. A target's ci.yml that already calls it fails `changes`, which runs everything, so a rollback is
   safe before that target's follow-up is reverted.

## Open Questions

None. The owner chose option B with the CI condition (2026-12-16).
