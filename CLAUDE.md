# troupe-run/infrastructure

This repository says how the troupe-run organisation builds software. It holds the org as code (OpenTofu, in
`tofu/`) and the development workflow every governed repository follows: its spec, and the guard that enforces it.
See [README.md](README.md) for the layout and [openspec/config.yaml](openspec/config.yaml) for the constraints every
change respects.

## How work happens here

Every change, however small, follows one path. The full guide is the org's
[CONTRIBUTING.md](https://github.com/troupe-run/.github/blob/main/CONTRIBUTING.md).

1. **An issue** says what and why.
2. **An OpenSpec change** says how: `/openspec-propose <name>`, on a branch named exactly `<name>`.
3. **`/openspec-apply-change`** builds it. A task is ticked only when its verification has run and passed.
4. **A draft pull request** closes the issue (`Closes #n`): `gh pr create --draft --body-file <literal path>`, with
   the body written to the file first. Claude reviews it; CI's legs and the plan wait until it's marked ready. Wait
   for its events with `gh event listen`, not a polling loop.
5. **Claude's review is acted on**, after the review of the last push: fix or answer each finding, resolve only nits,
   and raise decisions and disputed must-fixes with the owner. A must-fix fixed by a push gets no "fixed" reply;
   reply only when it needs a discussion, and then before pushing. The review resolves its own must-fixes once they're
   addressed, judging a reply to one when it's posted, and its nits once a push has fixed them, so a nit fixed by a
   push needs no reply or resolve; if that run fails, re-run it (`gh run rerun <id>`). Once the review of the last
   push has completed (the required `claude review completed` check passed, which also means its sessions together
   read every changed source and test file in full; prose it didn't read is a warning, and data is left to its tests;
   if it failed, re-run the run it names, or see "Claude's review" in the workflow doc if it failed for what it read)
   and leaves no must-fix or decision open, archive (step 6), and once that push's review is clean too, **mark it
   ready** (`gh pr ready <n>`): CI runs, and posts its plan as
   evidence, at once for a member's change to data files under `tofu/`, or once the owner approves the run when it waits for them. A merge needs every conversation resolved ([docs/development-workflow.md](docs/development-workflow.md)).
6. **`/openspec-archive-change`** runs once the review is clean, before marking ready. The archive is amended into
   the last implementation commit (`git commit -s --amend`), not a commit of its own, and lease-pushed. A later finding
   is folded into the commit it belongs to, and the archive stays
   ([docs/pull-requests.md](docs/pull-requests.md#working-on-a-pull-request)). Finish every push before the plan runs: each push
   plans again, and asks again for the owner's approval where the plan waits for one (README, "Changing the org"). The owner merges by rebase, through the merge
   queue, or the merge App queues a pull request that passes the safe-PR rule ([docs/pull-requests.md](docs/pull-requests.md#auto-merge),
   "Auto-merge"). An agent never merges.
7. **After the merge**, comment on the issue with the PR and the archived change, and check that every issue the PR
   mentions is in the state intended.

Commits are Conventional Commits, made with `git commit -s` (never a typed `Signed-off-by:`), and
`uv run scripts/check.py` passes before each one; run a commit in the background when its check can take minutes.
Stage paths by name, never `git add -A`: a re-saved `tofu/terraform.tfstate` once rode along (#198). After a rebase,
a worker updates its own pull request's branch with `git push --force-with-lease=<branch>:<full sha> origin <branch>`,
the tip it last fetched written out; any other force-push is the owner's.

**Nothing is applied to the org without the owner's approval of the saved plan.** CI applies `main` after the owner
approves the run's `apply` job; a local apply is the break-glass (README). Test GitHub behaviour on a throwaway
repository named `troupe-run/infra-probe-<topic>`, written out in every command, never a live one
([docs/development-workflow.md](docs/development-workflow.md), "Throwaway repositories"). Secrets come from 1Password
at run time and are never printed or pasted. A release milestone is closed only by a pull request setting its `state`
in `tofu/milestones.json` (CONTRIBUTING, "Milestones").

## Guardrails

Git hooks and Claude Code hooks enforce the path above. [docs/development-workflow.md](docs/development-workflow.md)
lists every rule. When one refuses an action:

- **Follow its fix.** Take another route to the same action only when the workflow doc, the README, a spec or a
  standard change documents it, and say so at the time, naming both. Otherwise stop and ask the owner; if they agree,
  raise an issue to document the route (#136, #217). The hooks aren't a security boundary, so getting round one is
  possible, and an undocumented route is exactly the shortcut they exist to stop.
- **If the rule seems wrong for the situation, stop and ask the owner.** Only a person, in their own terminal, can
  grant an override, and every use is logged.

The guard's files here are the source of the copies in troupe and the website (`guard_targets`). A change to them
reaches those repositories only by a delivery: a plan the owner approves, made from a commit whose CI is green on all
three OSes and whose delivery preview passed for each target. A change to them names both targets.

## Working here

- **Ask open decisions directly**, with a question the owner answers, during propose or as apply's first step.
  Running the next command isn't an answer, and a task is ticked "Done (owner)" only with what the owner said. A
  recorded "owner keeps X" may be an agent's summary: before it sets a live value, or anything costly to undo,
  confirm it in one line (#75 shipped the wrong value; #81 put it right).
- **Small, safe corrections** (stale wording, a dated link, a typo) don't get an issue each. Add each as a comment on
  the open "Minor corrections to batch" issue: file and line, what it says, what it should say. One change makes the
  batch later, and opens the next collecting issue on the board. Anything that changes behaviour gets its own issue.
- **Closing words close issues.** "close", "fix" or "resolve" (any form) right before an issue number, anywhere in a
  commit message or a pull request's description, closes that issue on merge, since a rebase puts every commit on
  `main`. For an issue that stays open, write "what finishes" or "part of" instead (#159, #288).
- **Another session may still be writing a half-made change.** Before the first write to a change someone else
  started, list its files again, right then. If an artifact appears, or the Write tool says it updated a file you
  thought was new, stop and read what's there.
