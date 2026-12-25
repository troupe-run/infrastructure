# Proposal

## Why

The `delivered-wording` rule only warns (infrastructure#658, design D6 of the archived change `delivered-wording`), so
a new copy of delivered wording in a target's test still gets in, and the next rewording here fails that target's
delivery preview again. Every target's tests are now clean (troupe#940, website#260, claude-plugins#24), so the rule
can refuse (infrastructure#672).

Measured on each target's `main` on 2026-12-25, as task 3.3 of `delivered-wording` did: no flags in troupe
(90ac1a06, 782 test files), website (1a38b175, 6) or claude-plugins (661f4cb6, 6), so no real copies and no false
positives. As a control, troupe at abb58df2, just before troupe#949, gives 5 flags, all real pins that #949 removed.

## What Changes

- The `delivered-wording` rule refuses: the commit hook refuses the commit and the `guard` check fails, naming each
  copy and the import to build it from. This is **BREAKING** for a target whose test copies delivered wording, and none
  does today.
- `next_step`'s comment saying its wording is unchanged because troupe's tests pin it goes: they no longer do.
- The rule's row in docs/development-workflow.md says it refuses, and the docstrings that say it warns are updated.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `guard-delivery`: "The delivered-wording rule warns until the targets are clean" is replaced by a requirement that
  the rule refuses.

## Impact

- `scripts/guard_wording.py`, `scripts/guard_facts.py`, `scripts/runner_capacity.py` (all delivered to troupe, website
  and claude-plugins), their tests, and docs/development-workflow.md.
- Reaches the targets only through a delivery the owner approves; each target's delivery preview must pass.
