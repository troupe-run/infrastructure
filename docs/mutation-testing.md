# Mutation testing

This is the part of the development workflow that tests the tests: the nightly mutation run, the report on each ready
pull request, and what each judges by. The guard's rules and the rest of the workflow are in
[development-workflow.md](development-workflow.md), and the gates a merge passes in
[pull-requests.md](pull-requests.md).

Mutation testing changes the code in small ways (a `+` to a `-`, a `<` to a `<=`) and runs the tests: a change no
test notices is a surviving mutant, which says a test is missing (spec: mutation-testing; #325). It reports and
never blocks a merge. Every number it judges by is in `scripts/mutation.json`.

**Which repositories.** `scripts/mutation.json`'s `repositories` is the one list of repositories that get coverage
and mutation testing: the scheduled run, the pull request report and the coverage gate (owner, 2026-11-18, #332).
Today it names troupe alone. The others keep complexity, the audit and linting. To add a repository,
in one pull request here: add its entry to `repositories` (what to mutate, with mutmut or Stryker), and, for
infrastructure itself, a `[coverage]` table in `quality-gates.toml`; another repository declares its own
`[coverage]` in its own pull request. Once applied, the scheduled run mutates it, and if it receives the guard's files,
the pull request report is delivered to it. Taking one off the list deletes its delivered copies.

**Nightly** (`.github/workflows/mutation.yml`, 03:23 UTC, on Linux with Python 3.15), each listed repository is mutated
at its `main` (mutmut for Python, Stryker for TypeScript). A module's score is the mutants caught as a percentage of
those caught, survived or reached by no test. A module is judged when it has at least 10 mutants and all of them ran
within the budget, and is **under** when its score is below 60% or below its recorded baseline. Each under module has
one issue in its repository, labelled `test-quality`, on the board, listing its surviving mutants: opened (at most 5 new
ones a run, lowest score first), updated in place, and closed when the module is back over both. A survivor on a line
changed since the last run names the pull request that added it, which GitHub shows on that pull request.

**Baselines only move up.** Each repository's `quality-gates.toml` holds, under `[mutation.baselines."<module>"]`,
the score a module may not fall below. The run never writes it: its summary, and each module's issue, give the
`[mutation.baselines]` entries to raise, and a person or agent raises them in an ordinary pull request (#326 tracks
doing that automatically). Lowering one, for example after deleting well-tested code, is an ordinary pull request
too. A dispatch can name one listed repository, or be a dry run that writes nothing and lists every score.

**On each ready pull request** (`.github/workflows/mutation-pr.yml`, delivered to the listed repositories), the
functions or lines it changed are mutated once, on its merge with its base, when it's marked ready or opened ready.
One comment lists the mutants that survive on changed lines, with the head it measured and the run's time. A later
push or a reopen mutates nothing, and the comment then says it measured an older head (#553). To mutate the current
head, add the `mutate` label, which the run takes off; re-running a run mutates the head it measured. It's a report:
not a required check, and it succeeds when it finds survivors. An agent may add `mutate` to its own pull request when
the report from when it was marked ready measured an older head (owner, 2026-12-19, #609). A run costs about 35
minutes of a runner and still doesn't gate the merge, so add it when the survivors need answering before the merge,
not as a routine step after every push. To answer a survivor, add a test that fails for it, or
exempt the line with the tool's own comment and a reason (`# pragma: no mutate`,
`// Stryker disable next-line <mutator>: <reason>`). Most of its time is mutmut's pass over the unit's selected tests.

**Only unit tests.** Mutation runs, nightly and on pull requests, run only each unit's selected tests: its `select` in
`scripts/mutation.json`, a directory under its `tests`. Every troupe unit selects `unit`, so `packages/*/tests/unit`
runs and `tests/integration` never does (owner decision, 2026-11-23; #394). The rest of `tests` is still copied
beside the source and never mutated, since the helpers both kinds import live there. A unit without a selection, or
with one outside its tests, is refused. Code that only integration tests reach shows as surviving, or as reached by
no test. That's the honest signal: no unit test checks it. Where that's intended, the module's baseline is lowered
by an ordinary pull request.

**mutmut's limits here.** It can't see code a test runs in a subprocess, so a function reached only that way counts
as reached by no test, and the issue says so. A selected test that can't run under its hooks at all is listed in
`scripts/mutation.json` under `deselect`, with its reason (troupe has none since #394). If a unit's selected tests
reach none of its code, mutmut stops after its stats pass; the run counts every mutant of the unit as reached by no
test, so its modules score 0 and their issues ask for unit tests, names the unit in the summary, and goes on (#399). A
pull request's unit whose changed functions have no mutants is logged as nothing to mutate (#496). Any other mutmut
failure fails the run. A run keeps the
repository's own pytest `addopts` except `--strict-markers`, the guard's tag plugin and troupe's kinds plugin, which
can't find their declarations or suites from mutmut's copy. For a
package's unit, the checkout's top-level entries are linked into its parent directory during the run, so a test that
finds the repository's root by counting directories finds it from inside the copy too, and the package's own other
entries (a plugin's `tools/` and `fixtures/`, its `pyproject.toml`; not caches, hidden entries or build output) are
copied beside its source.

**The runner's resources.** mutmut runs `max_children` mutants at once (`scripts/mutation.json`, 2 since #337: at 4,
troupe's run lost its hosted runner twice). While a run mutates, its job writes the runner's free memory, swap, disk,
load and running mutants once a minute, as `resources:` lines in the log and in `resources-<repository>.log` (the pull
request report's is `resources-pr.log`), uploaded with the report even when the run fails. The run's summary gives the
lowest free memory seen. If a runner is lost, its last readings in the log say what ran out. When the step ends, it also
keeps the kernel's and systemd's lines since it began from the sources that can say who ended it (the kernel's OOM
lines, systemd-oomd, and systemd on the runner's service or the run's scope) as `journal: ` lines and in
`journal-<repository>.log`.

**Where a survivor is placed.** A survivor's or crashed mutant's line comes from `mutmut show`'s diff, which counts from
the function's first line as mutmut renders it: the first of the comments directly above the `def`, when there are any,
since libcst attaches them to the function. `scripts/mutation_locator_check.py` checks the locator against real mutmut
(in a container: it needs mutmut, and runs no mutated code); at troupe 0515e2d it placed all 27,492 mutants right. Run
it again when mutmut's version moves (#377). If `git blame` can't read a survivor's line, that survivor is reported with
no commit, the run's log says why, and the scheduled run's summary names it as unattributed: one survivor's attribution never
costs the report.

**A runaway mutant ends only its own tests.** Each mutant's test process can run under a memory cap, `mutant_memory_mb`
in `scripts/mutation.json` (an address-space limit, `RLIMIT_AS`), so a mutant whose tests allocate without bound fails
on its own: mutmut records it and goes on, and the summary names it if it crashed. mutmut's own process, where its stats
and clean passes run and from which each mutant's process is forked, is never capped. The cap limits virtual size, which
runs well above resident size, so it's set from measured peaks, never by arithmetic: after each unit, the log's
`memory:` lines give mutmut's own peak virtual and resident size, the five largest mutant processes by name, and how
many processes recorded. It's 2,048 MB, set from dry run 44693481824's peaks: mutmut's own process reached 1,111 MB of
virtual size (553 MB resident) and the largest ordinary mutant 1,270 MB (453 MB), so the larger plus half, rounded up to
256 MB. The runaway mutant it stops had reached 5,289 MB before the cgroup's OOM kill ended every earlier troupe run at
about mutant 2,400 (#366). In CI the peaks go into `peaks-<repository>.log` (`peaks-pr.log`), uploaded with the
readings, and the step's exit trap, outside the contained run, prints the `memory:` lines from it, so a run its cgroup
kills still logs them (#371). The run's own cgroup (12G) stays as the backstop.

**A mutant can't stop the runner.** A GitHub step shares the runner agent's process group and user, so a mutant that
kills its own group, or signals every process (`kill(-1)`), or a run that exhausts memory, would kill the runner itself:
the job is lost, with no log (#341, #345, each proved by a probe). So each mutant's tests start a session of their own
(the plugin mutmut loads), and the whole run goes through `run_contained`, the same in both workflows. It runs under
`sudo systemd-run --scope` with `MemoryMax=12G`, no swap and `TasksMax=8192`, in its own PID namespace (`unshare`) and
session (`setsid`), back as the runner's user with the step's environment (`setpriv`). Whatever a mutant does ends at
most the run. Each run's scope is named for the run, the job and a UUID, and is released when it ends, even failed,
so no run takes another's name (#659). The step then says how the run ended, from that run's own evidence only: "never
started:" and what `sudo`, `systemd-run` or the wrappers printed, when the command never began; "ran out
of memory (MemoryMax 12G)" when a kernel line about OOM names this run's scope, whole (another scope whose name begins
with this one's doesn't count); otherwise "killed by signal N" or "exited with status N".

**Crashed mutants are named.** A mutant whose tests die (by a signal, or the tool's runtime error) is counted as caught,
and the report names it as it names a survivor: its name, path, line, change and the tool's exit code. The scheduled run's
summary lists them all, each having ended only its own test process. A mutant that ended the whole run isn't in the
report: the step says how the run ended. Excluding a mutant (`# pragma: no mutate`) is the owner's decision, made from
that list (#361).

**Each run resumes from the last** (#378). mutmut keeps every result as its mutant finishes, and keeps a function's
results while its code is unchanged (a hash of its own code, without line numbers or comments). So the run keeps
mutmut's state between runs in GitHub's cache: each unit's `.meta` files and `mutmut-stats.json` (about 3 MB for troupe;
the mutated sources are rebuilt on every fresh checkout), one entry per repository and run, the newest for the mutmut
version restored. Each unit runs whole with no mutant names, so mutmut skips every stored result: a run the budget stops
keeps what it finished and the next continues, and once filled a night re-tests only the functions that changed and
anything left unfinished. A dispatch can name one unit (`unit`); module globs aren't offered, since mutmut re-runs every
mutant a glob names. The summary says, per unit, how many results were carried from the kept state and how many were
tested in the run.

**Changed tests re-test what they reach** (#418). mutmut alone never re-tests a kept result for a test change: a new
test only gets a stats run (what it reaches), and an edited one isn't noticed. So the kept state records a hash of
every file under each unit's `tests`. Before a unit runs, the files changed since its state was saved name the tests
they could change: a changed test file its own tests, a changed helper the tests in every file that imports it
(directly or through other helpers), a changed `conftest.py` every test under its directory, and a changed file
that isn't Python every test. Every kept result of a function those tests reached is cleared, and mutmut collects
what they reach afresh. After mutmut's run, a function that gained a test (a new one, or one re-collected) has the
results it carried cleared, and mutmut runs once more for them if the budget allows; otherwise the next night tests
them. State saved without that record counts every test as changed, once. The summary names the changed test files
and how many results they cleared. A night with no test change runs mutmut once and clears nothing.

**What incremental runs can't see**, and the refresh that clears it. mutmut doesn't re-test a function's callers when
it changes; a helper a test reaches other than by an import (loaded by path, or run as a child) isn't traced to that
test; and mutmut only warns about non-Python files changed since its last full run (it
keeps cached results; the summary names those files). So every `full_refresh_days` (28, in `scripts/mutation.json`), or
on a dispatch with `full-refresh`, the run discards the kept state on purpose and refills; modules not yet reached again
aren't judged meanwhile.

**Lost or unfit state fails visibly.** Each run records what state it saved (`state-<repository>.json`, with its
report). If the previous run saved a unit's state and this run can't restore it (the cache evicted it, or it was lost),
the unit starts afresh, the summary names it, and the run fails. So does state from another mutmut version, or a unit
whose sources, tests or test selection moved in the settings. A `.meta` file that can't be read drops only that source file's results,
which are tested again, named, and the run fails. A save that doesn't land fails the run too. A first fill, with nothing
saved before, doesn't fail. Two runs overlapping despite the concurrency group can't drop each other's progress: the
save keeps the newest entry for every unit the run didn't run.

**Seeding the baseline** (runbook). After a change that empties the kept state (the first time, a mutmut upgrade, or a
lost cache), fill it with back-to-back dispatches: `gh workflow run mutation.yml -R troupe-run/infrastructure -f
repository=troupe -f dry-run=true`, wait for the run to end, and dispatch again. Each resumes from the one before (the
concurrency group runs them one at a time, and each restores the entry the last saved). Each run's summary shows
the carried and tested counts; the fill is done when every module is finished. Dry runs write no issues while the
baseline is partial; the first nightly run after the fill judges every module. If the schedule is disabled, reseed
first and re-enable it after (`gh workflow enable mutation.yml -R troupe-run/infrastructure`), so the nightly run
never judges a partial fill. The first run after a change of test selection (#394) discards the kept state, says
so, and fails visibly: that's expected, and the next dispatch resumes from what it saved.

**Running it locally** (owner, 2026-12-05). Never run mutation testing locally with the full test suite: a `kill(-1)`
mutant would kill every process of your login, which macOS can't contain, and others have run away with memory. A worker
fixing a test-quality issue may run mutmut on its machine only with the unit tests, on the one module it's working on,
with at most 2 children, and only while holding the full-check slot ([Agents working in
parallel](pull-requests.md#working-on-a-pull-request)). A module that sends signals (`os.kill`, `killpg`, `signal`) or
manages processes is never run locally: run it in a container. Run it in a throwaway clone. On macOS, `mutant_memory_mb`
(setrlimit `RLIMIT_AS`) raises ValueError, which counts every mutant as caught: set it to null in the clone's copy of
`scripts/mutation.json` only, never in the repository, and watch memory, since there's then no per-mutant cap. CI's
report stays the judge. A tests-only pull request changes no mutated file, so put the local per-module scores and each
survivor's reason in its body. The scripts' tests never run a mutant.
