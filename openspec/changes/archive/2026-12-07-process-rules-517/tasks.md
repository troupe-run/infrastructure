# Tasks

## 1. The docs here

- [x] 1.1 Add "Bypassing the queue" to `docs/pull-requests.md`, "Working on a pull request": the queue's run is
  skipped, so rebase onto `main`, run the full check, and CI passes on that head, before asking; the request says all
  three are done. Verify the paragraph covers each scenario of "The workflow says what a bypass merge needs first".
- [x] 1.2 Add "Waiting on GitHub" there: `gh event listen` rather than polling; the guard runs from the worktree's
  own copy, so a branch from before 63161f75 (troupe: cfffcde9) refuses it; check with
  `git merge-base --is-ancestor`; poll at 60 to 90 seconds there, and don't rebase only for this. Verify
  `git merge-base --is-ancestor 63161f75 HEAD` succeeds on this branch and fails on 63161f75's parent, and that the
  guard on this branch allows `gh event listen --resource <PR URL> --event <type>` (`guard.gh_decision`).
- [x] 1.3 In "Agents working in parallel", add one sentence: a flaky-test hunt in troupe runs only with
  `scripts/flake_hunt.py` under the slot, with its limits in troupe's `contributing/flake-hunt.md` (linked by its full
  URL). Verify the link resolves on GitHub (`gh api repos/troupe-run/troupe/contents/contributing/flake-hunt.md`).
- [x] 1.4 Extend README's "Ask for one plan approval": once the owner has approved the plan, push nothing; before it
  reaches the owner, archive, run the full check (size gate included) and put every task's evidence in the branch; a
  plan needed as evidence that can't run locally is asked of the owner (`uv run scripts/tofu.py plan` in the
  worktree), not got by pushing; a late nit gets a thread reply and a follow-up issue on the board; a must-fix after
  the approval is told to the owner before the push (design D4; owner decision, 2026-12-07). Verify each scenario of
  the requirement is answered by the text. Done: late nit (reply naming a follow-up issue on the board, no push), plan
  evidence (`uv run scripts/tofu.py plan` asked of the owner), ready with evidence missing (archive, full check,
  evidence first) are each a sentence of the README paragraph.
- [x] 1.5 Check sizes and links: `docs/development-workflow.md` unchanged (`git diff --stat origin/main --
  docs/development-workflow.md` empty), README and `docs/pull-requests.md` under the size gate, and every relative
  link in the changed files resolves. Verify with `uv run scripts/check.py`.

## 2. troupe's flake-hunt limits (design D2)

- [x] 2.1 Ask the orchestrator for a troupe worktree and an issue on the board for the limits, and hand it the text:
  `--load` of 2, never more than 4; one hunt at a time; only while holding the full-check slot; never load made by
  hand (busy loops, parallel processes); the 2026-11-12 incident (twenty busy loops, load 214, other sessions' guard
  hooks timed out). Verify the troupe issue exists and is on the board (`gh issue view <n> -R troupe-run/troupe
  --json projectItems`), and record its number here. Done: troupe-run/troupe#710 (Task, on the board, Todo); the
  orchestrator launches its troupe worker (owner decision, 2026-12-07).

## 3. Integration

- [x] 3.1 Write the list of what the claude-plugins `worker` and `orchestrator` skills can drop, each with the section
  it points to, into the pull request's description, and open an issue in troupe-run/claude-plugins for it, on the
  board. Verify the issue is on the board. Done: troupe-run/claude-plugins#4, on the board (Todo).
- [x] 3.2 Run `uv run scripts/check.py` and `openspec validate process-rules-517 --strict`; verify both pass. Done 2026-12-07: "check: all gates passed"; "Change 'process-rules-517' is valid".

## Workflow follow-up

- Archive before marking ready (`/openspec-archive-change`); this change needs no plan approval (no path OpenTofu
  reads), but follows the no-push rule anyway.
- After the merge: comment on #517 with the PR and the archived change.
