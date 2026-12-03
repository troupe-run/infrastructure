# Design: guard-limit-600

## Context

The guard runs `scripts/check.py` (or the declared scopes) before every commit and stops it after
`CHECK_TIMEOUT_SECONDS`. The constant is the single source: `commit_checks` takes it as its default,
`test_guard_commit_rules.py` checks that, and `test_guard_docs.py` builds the docs sentence ("the commit refused after
N minutes (`CHECK_TIMEOUT_SECONDS`") from it. Claude Code stops a foreground Bash command after 600 s.

## Goals / Non-Goals

**Goals:**
- Limit of 600 s, delivered to troupe and website.
- The spec, the docs and the agent note agree with it.

**Non-Goals:**
- No per-repository limit or override setting: the single default stays as it is.
- troupe's CI per-leg limit (troupe#609) and anything else in troupe are out of scope.

## Decisions

- **D1. Change the constant only.** The tests already tie the docs and the default to the constant, so a test
  changing the value would add nothing new to check.
- **D2. Keep the background advice for agents, reworded.** With both limits at 600 s, a check that reaches the
  guard's limit would see the tool's own kill at the same moment. The agent would then lose the guard's refusal
  message, which names the timeout. Running a commit that may take minutes (troupe's, about 7 minutes and longer
  under load) with `run_in_background` keeps that message. Orchestrator correction (2026-12-03), instead of dropping
  the note.

## Risks / Trade-offs

- **A slow machine refuses a commit that would have passed.** troupe's check takes 418–441 s at a load of 12–22, a
  margin of about 160 s. Under heavier load it could pass 600 s, and the commit is refused with a message naming
  the timeout. The owner accepted this margin when choosing 600 s. If it recurs, that's a new issue: faster tests,
  or a scoped commit.
