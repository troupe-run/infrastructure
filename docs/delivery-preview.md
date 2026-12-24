# The delivery preview

This is the part of the development workflow that checks a delivery against each target before it's applied, and says
how a target tests the files it receives. The rest is in [development-workflow.md](development-workflow.md).

A delivery lands on each target's `main` with no pull request, so the target's own CI sees it only afterwards. On
2026-12-03 two applies turned troupe's `main` red after a clean plan (#456, #458), and that dropped its queued pull
requests. The delivery preview runs each target's checks on what the delivery would make of its `main`, before the
merge and again before the apply (spec: `guard-delivery`; #460).

**What runs.** CI's `deliveries` job ("which targets does the delivery change?") evaluates the OpenTofu locals the apply
reads (`guard_deliveries` in `tofu/guard_delivery.tf` and `dependabot_files` in `tofu/dependabot.tf`). It compares
each target's files, content and mode with its `main`. A file the target's current `.github/guard-delivery.json`
lists that the new delivery drops counts too. For each target the delivery changes, a
`delivery preview (<target>)` job fetches the target's `main`, writes the delivered files over it, deletes the
dropped ones, and runs, from the target's root:

```
uv run scripts/check.py --delivery
```

Exit 0 passes. The required check `delivery preview` reports on every run but a draft's. It passes when every changed
target passed, or when no target changes, which it says. It runs on each ready pull request, each merge group and each
push to `main`. The plan of `main` waits for that last run, so a target that moved after the merge queue is checked
again before the apply. All of it is `scripts/delivery_preview.py`. No list of delivered files is kept for it.

**What a target owes.** Each target owns its `--delivery` set: its fast checks of the files it receives, in minutes,
not its full suite. troupe runs ruff, ruff format, mypy on `scripts/` and its `scripts` tests (troupe#622). website
and claude-plugins run their `check.py` tests. The entry point runs on Linux after `uv run` alone, on a working tree
the delivery has changed with nothing committed, and must install whatever else it needs itself. A target with no
`scripts/check.py` fails the preview, naming the target, and a `check.py` that refuses `--delivery` fails it with its
usage error. Neither is ever skipped.

**What a pass means.** A passing preview means the target's own checks pass with the delivery in place. It doesn't mean
every delivered behaviour was checked: a delivered function no target test reaches passes there whatever it does.
This repository's tests cover the delivered files at their source.

**When it fails.** The failing job names the target and the command, and its log holds the target's output, such as
`check: tests failed` and pytest's report. Either the delivery breaks the target, so fix the source here, or the
target needs a change of its own first, through its own pull request, and then a re-run here. If the target's `main`
is red without the delivery, every preview of it fails until that's fixed. A failure that is only a reworded message
means a target's test copies delivered wording. Change that test to build the text from the script (see "Testing a
delivered script in a target", below), through its own pull request, rather than reverting the rewording here.

**Replaying a delivery locally**, for any revision of this repository against any revision of a target:

```
uv run --no-config --no-project --python 3.15 scripts/delivery_preview.py run --target troupe \
  [--from <infrastructure revision>] [--target-ref <target branch or commit> | --target-dir <checkout>]
```

`deliveries` prints what each target receives, as JSON, and `changed` prints which targets a delivery changes. For a
target revision older than its entry point, `--entry-point-from <path to a check.py>` copies one in first. That's for
replays only.

## Testing a delivered script in a target

A target's own tests check what the target owns: how it calls a delivered script, which case was hit, and which of its
values appear. They never copy a delivered script's wording. A sentence copied into a target's test fails that target's
delivery preview as soon as this repository rewords it, though nothing in the target broke (#658).

Where a test needs a delivered sentence, it builds the expected text from the delivered script:

- **through a constant the script exports**, such as `runner_capacity.CAPACITY` or `guard.HOOKS_PATH`, rather than
  typing its value;
- **through a function called with the test's own values**: `runner_capacity.leg_line(name, next_step(leg, now))` for
  the line `legs` prints, `result_problem(...)`, `quality_gates.size_problem(...)`, `guard.hooks_activated(...)`,
  `guard_pytest.report_text(guard.tag_violations(...))`;
- **by calling the delivered function the target wraps** with the same inputs, and expecting what it returns. For
  example, `guard.check_paths(<the same declaration>)` raises the `CheckPathsError` whose text the target prints, and
  `guard.openspec_strict(..., run=<the test's runner>)` gives the notes and decision a target's `openspec_pinned.py`
  prints.

Machine contracts are different: a command's flags, an output key such as `scope=`, a `::error::` line, an exit code.
They're an API, so a target may assert them as written, and changing one is a breaking change made in both
repositories.

When a target needs a sentence that no constant or public function gives, ask here for one to be exported, rather
than copying it. The exact wording of every delivered sentence is tested here, at its source. The `delivered-wording`
rule ([development-workflow.md](development-workflow.md#rules)) flags a test that copies 5 words or more.
