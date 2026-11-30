# Design

## Context

The guard runs `scripts/check.py` from git's pre-commit hook and stops it after `CHECK_TIMEOUT_SECONDS`
(`commit_checks` in `scripts/guard.py`), refusing the commit with a message that reads the constant. The constant is
the only place the value lives in code; `docs/development-workflow.md` and the development-workflow spec state it in
minutes. `scripts/guard.py` is delivered to troupe and website (`tofu/guard_delivery.tf`), so one value governs all
three repositories.

## Goals / Non-Goals

**Goals:**
- One limit, 900 s, in every governed repository once delivered.
- Agents know their own tool limit is now shorter than the guard's.

**Non-Goals:**
- A per-repository limit, or a limit set from the environment. troupe's suite getting faster is troupe#587.
- Changing the Claude Code hook timeouts in `.claude/settings.json` (30 s): they cover the guard's per-tool-call
  decision, not the commit's check, which runs in git's hook inside the agent's `git commit` command.

## Decisions

### D1: 900 s, the owner's figure

The owner chose 900 s on 2026-11-30 (#445). It gives troupe's ~595 s suite about 50% headroom for a loaded machine.
Alternatives: a per-repository value in `scripts/check-paths.toml` (more surface for one repository's problem, and the
limit's job is to catch a hung check, which 900 s still does); no limit (the spec requires the check never to be
endless).

### D2: The agent note sits beside the limit

Claude Code stops a foreground Bash command at 600 s (its maximum), which is now shorter than the guard's limit, so an
agent's `git commit` in the foreground could be killed by the tool while the check would still have passed. The note
goes in "What a commit runs" in `docs/development-workflow.md`, next to the limit it's about: run a commit whose check
can take longer than 600 s with `run_in_background`. It is guidance, not a guard rule: the guard can't see how a
command was launched.

### D3: A test ties the doc to the constant

The doc stating "10 minutes" is how the value has been told to people. A test in `scripts/tests/test_guard_docs.py`
(tagged `docs`, since it reads a file in that scope) reads `docs/development-workflow.md` and requires it to state the limit as `CHECK_TIMEOUT_SECONDS / 60` minutes, so a
later change to either fails until both agree. The existing "defined once" test already ties `commit_checks`'s default
to the constant. Alternative: a test that the constant equals 900 (it would only restate the line it tests).

## Risks / Trade-offs

- [A hung check now holds a commit 5 minutes longer] → acceptable; the output streams as it runs, so a person sees it
  hang, and a hang is rare against a slow suite that's routine.
- [An agent runs a long commit in the foreground and Claude Code kills it at 600 s] → the note in D2; a killed commit
  makes no commit, so nothing half-done is left.

## Migration Plan

Merge, then the owner approves the `tofu` workflow's apply on main, which delivers `scripts/guard.py` to troupe and
website. Rollback is the same path with the old value.
