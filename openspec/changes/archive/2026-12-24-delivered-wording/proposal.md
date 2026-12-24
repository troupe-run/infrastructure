# Proposal

## Why

The targets' own tests copy the wording of what infrastructure delivers to them, so a delivery that only rewords a
message fails a target's delivery preview, though nothing in the target broke (#658). On #656, `runner_capacity.py
legs` gained a clause, troupe's `test_capacity_legs.py` failed on it (run 51502747612), and the wording was reverted,
at the cost of a push and a second plan approval. A survey of the three targets' `main` on 2026-12-24 found 34 such
assertions (troupe 22, website 7, claude-plugins 5), across `runner_capacity.py`, the guard and its OpenSpec check,
`guard_pytest.py`, `quality_gates.py` and `ci_paths.py`. The owner plans a pass over troupe's messages (troupe#933),
so this will happen again soon.

## What Changes

- **A target tests its wiring and the case that was hit, not the delivered sentence.** Where a target needs the text,
  it builds the expected value from the delivered script: a constant it exports, or a function called with the
  values the target owns (the job name, the pull request number, the attempt from its own `ci.yml`). The exact
  sentences are tested only here, at their source. Decided 2026-12-24 (option A, relayed by the orchestrator).
- **Delivered scripts export each sentence a target needs** that it can't get by calling a public function with its
  own inputs:
  - `runner_capacity.leg_line(name, then)`, the whole `::error::` line `legs` prints;
  - `guard.hooks_activated(configured)`, the notice `activate_hooks` gives;
  - `quality_gates.size_problem(...)`, made public from `_size_problem`;
  - `guard_pytest.report_text(found)`, the teardown report of tag violations.

  The rest are already reachable this way: `next_step`, `result_problem`, `check_paths` (its `CheckPathsError`),
  `tag_violations`, `openspec_strict` with the test's own runner, and `ci_paths.decide`.
- **A new guard rule, `delivered-wording`,** flags a test file in a receiving repository that copies a delivered
  script's sentence: a string literal sharing a run of at least 5 words with a string in a delivered `.py` file. It
  names what was copied, from which file, and the import to build it from. It ships warning, not refusing, until the
  three targets are clean; a later delivery turns it to refusing.
- **The docs**: a section, "Testing a delivered script in a target", and the rule's row in the rule table.
- **Then, as their own pull requests, launched after this one's apply**: troupe, website and claude-plugins switch
  their pinning tests to the exports (tests aren't delivered). Three of troupe's tests also retype a delivered
  constant (`CAPACITY`, `NO_RUNNER`, `HOOKS_PATH`) and switch to importing it. A last delivery turns the rule to
  refusing and closes #658. This pull request is part of #658, not its close.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `guard-delivery`: a target's tests build delivered wording from the delivered script, and a delivered script
  exports the sentences a target needs. It also gets the `delivered-wording` rule, which warns while the targets
  migrate. The rule is a guard rule, but it judges only receiving repositories, and `development-workflow`'s spec is
  at its size ceiling (`quality-gates.toml`).

## Impact

- Delivered, to every target in `guard_targets` (troupe, website, claude-plugins):
  - `scripts/runner_capacity.py`: `leg_line`, which `legs` prints with.
  - `scripts/guard.py`: the new rule, run in the commit hook, and re-exports of the new names.
  - `scripts/guard_range.py`: the new rule, run in the `guard` check.
  - `scripts/guard_wording.py` (new): the rule. It's added to `guard_files` and `GUARD_MODULES`, so the plan shows
    one new file per target.
  - `scripts/guard_facts.py`: `hooks_activated`, the rule's id, and the new module in `GUARD_MODULES`.
  - `scripts/quality_gates.py`: `size_problem`.
  - `scripts/guard_pytest.py`: `report_text`.
  - `tofu/guard_delivery.tf`: the new module in `guard_files`.
- `docs/development-workflow.md`'s rule table. "The delivery preview" moves to a new `docs/delivery-preview.md`, with
  the new section, so the page stays under its size ceiling, which is lowered to match.
- No wording changes in this pull request, so each target's preview passes with its tests as they are. The rule
  only warns, so a target commit that touches a pinning test still lands.
- Follow-ups, as their own tasks (tasks.md, groups 6-9): one pull request in each target, and the delivery that turns
  the rule to refusing.
