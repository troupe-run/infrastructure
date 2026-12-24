# Proposal

## Why

On 2026-12-24 a flaky test dropped #657 from the merge queue (#659; merge-group run 51527312671). The mutation
workflows' containment block names its systemd scope `mutation-<run id>-<job>-$RANDOM`, and under CI every contained
test in the job shares the run id and job, so two tests drew the same name. The first was the out-of-memory test,
whose scope is left loaded, failed, after the kernel kills it; the second `systemd-run` couldn't start a scope of that
name and exited 1. The block then looked in the kernel's log for any line holding the unit's name as a substring and
"oom", found the first test's lines, and reported "the mutation run ran out of memory" for a command that never ran.

Three faults compound, and each is in the workflows themselves, so a real run can hit them too:

- **A unit name that isn't unique.** `$RANDOM` gives 32,768 names, and nothing makes a name unused before it's taken.
  A scope that failed (as an out-of-memory one does) stays loaded until someone resets it, so it blocks its name.
- **A substring match.** `grep -F "$unit"` matches `…-612` against the lines of `…-6129`: a prefix is enough, with no
  collision at all.
- **A start failure read as an outcome of the run.** Any non-zero status with a matching line is reported as out of
  memory, including a scope that never started. A failed `systemd-run` on a real run would send its reader the wrong
  way.

## What Changes

- **Each contained run's scope has a name no other run in the job, or on the runner, has**: the run id and job as
  now, then a UUID from the kernel (`/proc/sys/kernel/random/uuid`) in place of `$RANDOM`.
- **A scope is unloaded once it ends, whatever its result** (`CollectMode=inactive-or-failed`), so a run that ran out of
  memory leaves no failed unit holding its name or cluttering the runner.
- **The out-of-memory check reads the kernel's lines for exactly its own scope**: a line counts only when one of its
  fields (the cgroup path's last part, as in `oom_memcg=/system.slice/<unit>.scope`) is the scope's full name.
  A name that's a prefix of another's no longer matches it. The check is a shell function of its own, so it's tested
  with journal text on every OS, not only on CI's Linux.
- **A scope that never started is reported as that**: `::error::the mutation run never started: <systemd-run's
  error>`, never as out of memory, a signal or the command's status. The contained bash records that it began before
  it runs the command, so "never started" is known, not guessed from the status. The step's status is still the one
  `systemd-run` returned.
- **Tests**: two contained runs in one job get different units; a unit that's a prefix of another doesn't match the
  other's lines; a start failure, with out-of-memory lines for its unit in the journal, is reported as never started.
  The containment tests move from `scripts/tests/test_mutation_workflows.py` (46.8 KB, near the 48 KiB size gate) to
  `scripts/tests/test_mutation_containment.py`, rather than raise a `[size.allow]` ceiling.
- **The other workflows** were checked, delivered or not (`auto-merge`, `claude-review`, `dependabot-*`, `guard`,
  `hold-label`, `milestones-notice`, `rerun-capacity`, `schedules` and this repository's own): only `mutation.yml` and
  `mutation-pr.yml` start systemd units, read the journal for a verdict, or name anything from `$RANDOM`. Both carry
  the one block, which a test keeps identical.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mutation-testing`: a new requirement, "The step judges the contained run by its own evidence": unique cgroups,
  released when they end; another cgroup's lines never count; a run that never started is reported as that.

## Impact

- `.github/workflows/mutation.yml` and `.github/workflows/mutation-pr.yml`: the containment block. The scheduled run
  stays here; `mutation-pr.yml` is delivered to the repositories `scripts/mutation.json` lists
  (`mutation_report_files` in `tofu/guard_delivery.tf`), so its fix reaches them through the owner-approved delivery
  plan.
- `scripts/tests/test_mutation_workflows.py` and the new `scripts/tests/test_mutation_containment.py`.
- `docs/mutation-testing.md`: the paragraph on how the step reports a run's end.
- No secret, token or permission changes; the mutate jobs still hold no secret.
