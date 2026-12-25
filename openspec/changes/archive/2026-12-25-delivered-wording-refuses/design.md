# Design

## Context

The rule, its tests and its warn-first switch came with the archived change `delivered-wording` (design D3-D6).
`WORDING_REFUSES` in `scripts/guard_wording.py` decides, in one place, whether a flag is returned as a refusal or
printed as a warning and allowed; a test already covers the check refusing with the switch set. See proposal.md for
why it turns now, and for the measurement.

## Goals / Non-Goals

**Goals:**
- Every flag refuses, in the commit hook and in the `guard` check, in every target.
- Nothing left saying the rule warns: docstrings, the workflow doc's row, the spec, `next_step`'s comment.

**Non-Goals:**
- Changing what the rule flags (5 words, the own-code excuse, docstrings): the measurement shows it clean as it is.
- The two real pins the rule's 5-word minimum misses (delivered-wording tasks 6.3, 6.5): those were fixed in troupe.

## Decisions

### D1. Set the switch, keep it

Set `WORDING_REFUSES = True`, as #672 says, rather than deleting the switch and the warning path. The switch stays
the one place to turn the rule back to warning if a false positive turns up in a target after delivery, which is a
one-line change and a delivery rather than restoring code. Its warning path keeps its tests, which set it False.

Alternative: delete `WORDING_REFUSES`, `wording_warning` and `_judged`, so the rule reads like every other. Rejected
for now: it would make going back a code change, and #672 asks for the switch to be set.

### D2. Tests pin the default and both paths

The existing test asserting `WORDING_REFUSES is False` becomes one asserting it's True. The commit hook and the
`guard` check each get a test, at the default, that a copy is refused under `delivered-wording`; the warning tests
monkeypatch the switch to False, as the refusal test monkeypatched it to True before.

## Risks / Trade-offs

- [A target's main gains a copy between the measurement and the delivery] → the delivery preview runs each target's
  checks with the delivered files, but the rule judges only changed test files, so it wouldn't show there. Measure
  again on each target's `main` right before asking for the delivery, and put that in the PR.
- [A false positive in a target after delivery blocks a contributor's commit] → the owner can grant an override, and
  D1 keeps the switch for turning it back to warning by a delivery.
