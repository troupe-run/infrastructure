# Design

## Context

The coverage failure is raised by `unreviewed()` in the `completed` job's step "Did the review of this head
complete?" in `.github/workflows/claude-review.yml`. Its message already names `gh run rerun <id>` from `RUN_ID`. The
step has `REPOSITORY` (`github.repository`), but not the pull request's number. The owner's bypass itself is
described in README's "The owner's bypass works only on pull requests". The guard refuses `gh pr merge`, with or
without `--admin`, to agents (`owner-only`).

## Goals / Non-Goals

**Goals:**
- The failure and the workflow doc both name the exact command, so the owner doesn't have to look it up.

**Non-Goals:**
- Any change to what the gate measures or decides (owner, 2026-12-17, on #280).
- Any change to the guard's `owner-only` rule.
- The other failures `fail()` raises (a review that didn't complete). Their fix is a re-run, not a bypass.

## Decisions

- **Fill in the number and repository.** Pass `NUMBER: ${{ github.event.pull_request.number }}` (the name the workflow's other steps use) to the step, so
  the owner can copy the command as it stands. Accept the number only if it's all digits, and the repository only if
  it's `troupe-run/<name>` with GitHub's name characters. Otherwise print the `<n>` or `troupe-run/<repo>` placeholder.
  The message is only shown, never run, so a placeholder is the safe outcome; guessing a value would point the owner
  at the wrong pull request.
- **Say why the owner needs a command at all.** The message says auto-merge stays blocked on the failed check, which
  is what happened on #602. The doc adds that the guard refuses the command to agents, so a worker reading the
  failure asks the coordinator instead of trying it.
- **Name the route in two places, the doc and the message.** The doc is what workers read before they open a pull
  request. The message is what the owner sees on the failed check.
- **Add a requirement rather than modify the existing one.** "The check fails unless every changed source and test
  file was read in full" already says a failure "SHALL say how to get a review that reads the code". Folding the
  route into that sentence takes its description past the 500-character limit, so the route gets a requirement of
  its own, and the existing one is left untouched.

## Risks / Trade-offs

- [The message gets longer] → It's one clause, and the 50-file list before it dominates anyway.
- [Naming an admin command in a public check could read as an invitation] → It says "only the owner", and the guard
  refuses it to agents whatever the message says.
