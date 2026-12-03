# Design

## Context

- What the App delivers is decided by OpenTofu locals. `tofu/guard_delivery.tf` sets `guard_deliveries` (the files
  and their content for each target) and `guard_lists` (each target's `.github/guard-delivery.json`).
  `tofu/dependabot.tf` sets `dependabot_files`, each repository's `.github/dependabot.yml`.
- `scripts/tests/test_delivery_targets.py` already evaluates the guard locals with `tofu console` in a scratch
  module. The reason: `tofu console` on `tofu/` reads the encrypted state, which needs the passphrase. The scratch
  module is the locals block with the targets' `module.repo_*.name` references replaced by names, and the
  repository's delivered directories linked beside it so `file()` reads the real sources. It needs no secret.
- troupe and website are public, so CI can clone their `main` without a token.
- tofu.yml plans `main` only after CI on that commit succeeds (`workflow_run`, conclusion `success`). So a red CI
  run on a push to `main` holds the apply.
- Owner decisions (2026-12-03): the class is fixed centrally in two halves (troupe#622 is troupe's), and each
  target owns its checks behind `uv run scripts/check.py --delivery`. The targets' entry points merge before this
  change.
- Today's two breaks were both in troupe's `scripts/tests/workspace/unit/test_python_versions.py`: 54 failures on
  troupe a7d7cdc4, the commit before troupe#616.

## Goals / Non-Goals

**Goals:**

- Catch, before the merge and again before the apply, a delivery that would turn a target's `main` red in the checks
  the target names.
- Read the delivery from the same locals the apply reads.
- Skip quickly when a delivery changes nothing in a target.
- Make a replay possible: any infrastructure revision's delivery against any target revision.

**Non-Goals:**

- Running a target's full suite, or its matrix of OSes and Pythons. The entry point is the target's fast set, on
  Linux.
- Choosing a target's checks. That's the target's job.
- Using the real plan. A pull request's plan needs the owner's approval and the App's key. The locals give the same
  contents without either.
- Checking the `.github` repository, which receives no guard delivery.

## Decisions

### D1. One script evaluates the delivery: `scripts/delivery_preview.py`

`delivery_preview.py deliveries [--from REV]` prints JSON: for each guard target, `{path: content}` for every file
the apply would write (the guard's files, the mutation report's files where listed, `guard-delivery.json`, and that
target's `dependabot.yml`). It also gives the mode each file has in the source. It builds the same scratch module
the test builds. The test's fixture moves into the script, and `test_delivery_targets.py` calls it, so the test and
CI read one evaluation.

`--from REV` evaluates another infrastructure revision: `git archive REV` into a temporary directory, then the same
evaluation there. This is for the replay (D7) and local checks.

*Alternative:* parse the `.tf` text with `scripts/tofu_text.py`. That can't evaluate `setunion`, the mutation list
or `file()`. It would be a second reading of what tofu decides, which is the list-kept-twice that #460 rules out.

### D2. What changes in a target, including removals

For each target, the script reads the target's `main`: a shallow clone of `https://github.com/troupe-run/<target>`,
or `--target-dir` locally. A file *changes* if its content or mode differs from the delivery. A file is *dropped* if
the target's current `.github/guard-delivery.json` lists it and the new delivery doesn't, the way the apply deletes a
`github_repository_file` that leaves the map. A target with nothing changed or dropped is unchanged.

### D3. Overlay, then the target's entry point

`delivery_preview.py run --target T [--target-ref REF] [--target-dir DIR] [--from REV]` clones the target, or uses
`--target-dir`, at REF (default `main`). It writes every changed file with its source mode, deletes the dropped
ones, and runs `uv run scripts/check.py --delivery` from the target's root with its output streamed. The result:

- no `scripts/check.py` → exit 1, `T: no scripts/check.py, so the delivery can't be checked (spec: guard-delivery)`;
- non-zero exit → exit 1, `T: uv run scripts/check.py --delivery failed (exit N)`, written as a `::error::` line
  under GitHub Actions;
- unchanged target → exit 0 with a notice, and no clone is kept.

The overlay leaves the working tree modified and commits nothing. A target's entry point must work on such a tree
(the contract sent to the targets on 2026-12-03).

### D4. Jobs in ci.yml

- `deliveries` ("which targets does the delivery change?") needs no other job, since `changes` doesn't run on a
  merge group. It's skipped on a draft and runs on everything else, including the merge queue and pushes to `main`.
  It sets up tofu and uv, and runs `delivery_preview.py changed`, which prints the changed targets as a JSON list for
  a matrix. The answer comes from contents, not changed paths, so a delivery can never be missed by a path filter.
- `delivery-preview` is a matrix over that list, named `delivery preview (<target>)`. It runs `run --target`.
- `delivery-preview-result`, named `delivery preview`, is the required check. It always runs, except that a draft
  makes it skip. It names never-started legs with `runner_capacity.py legs`, as `guard tests` does. It passes when
  the matrix passed or was empty. A failed `deliveries` fails it, because nothing proved the delivery harmless.

The decision job evaluates locals and diffs contents, so a push to `main` costs a minute when nothing changes. It
doesn't rely on `queue_passed.py` to skip on `main`, because a target can move between the queue and the apply. That
case is the third scenario of "A delivery is checked against each target's main".

### D5. A required check, added by plan

`tofu/required-checks.json` adds `delivery preview` to infrastructure. After the owner approves that apply, open
infrastructure pull requests need a fresh run before it reports (memory: a new required check blocks open PRs). The
change lands in the same PR. Its own run reports `delivery preview` before the rule exists, so the merge isn't
blocked.

### D6. Ordering with the targets

Until troupe's and website's `--delivery` merge, the preview of a delivery that changes them fails with argparse's
usage error. That's correct behaviour under the spec, and it's why the owner set the order: the targets' entry
points first, then this change. This PR stays a draft until both have merged.

### D7. The replay that shows today's breaks

Using `run` with `--from` and `--target-ref`:

- #456: `--from f9fcb18` against troupe at the commit before #456's deliveries (`20187fd6^`);
- #458: `--from 25f9b43` against troupe `c49df4b1`, the commit before #458's deliveries.

troupe a7d7cdc4, the commit before troupe#616, already holds both deliveries, so the preview finds nothing to change
there and runs nothing. The commits before each delivery are the state each apply previewed.

Those troupe commits predate `check.py --delivery`. So for the replay only, troupe's `scripts/check.py` from the
#622 branch (troupe#629) is copied in first (`--entry-point-from`, a replay-only option that says so in its help). Each
should fail naming troupe, with `test_python_versions.py`'s failures in the log. For the passing case, an older
delivery (`--from f9fcb18`) on troupe#629's tip changes three files and removes `runner_capacity.py`, and should pass.
The outputs go in the PR description as evidence.

## Risks / Trade-offs

- **Run time.** troupe's `--delivery` measured about 4.5 min locally at load 30 on 4 workers. On a hosted runner
  it should be 2-3 min plus `uv sync`. Only pull requests that change troupe's delivery pay it. Mitigation: the
  target owns the set and can trim it.
- **A target's main is red on its own.** Then every delivery to it fails the preview. That's honest: an apply then
  would land on a red `main`. The message names the target, so it reads as the target's problem. The owner can
  still merge with an override if a delivery is the fix.
- **Moving target.** The pull request's preview ran against a `main` that may move before the apply. The push to
  `main` re-checks, and the apply waits for that run (D4).
- **Network.** Cloning and `uv sync` can flake. A failure is a red run to re-run, never a pass.
