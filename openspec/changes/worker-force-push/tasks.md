# Tasks

## 1. Telling a force-push from an ordinary push (offline)

- [ ] 1.1 Add the `force-push` rule to `guard.RULES` and a row for it in docs/development-workflow.md's rules table
  (Claude, what it refuses, the fix, overridable). Verify `test_guard_docs.py` passes.
- [ ] 1.2 Write the force detector (design D1): `-f`, `--force`, `--mirror`, `--force-with-lease[=...]`,
  `--force-if-includes`, a short cluster with `f`, a `+` refspec. An ordinary push isn't judged. Verify with tests for
  each force shape and each ordinary push in the spec's scenarios, and with a hypothesis property test against a
  separately written option table: every force is judged, and no ordinary push is.
- [ ] 1.3 Write the shape parser (design D2): exactly
  `git [-C <dir>] push --force-with-lease=<branch>:<full sha> [--force-if-includes] origin <branch>|HEAD:<branch>`.
  Each refusal's fix gives the allowed command, with the branch and the SHA of `refs/remotes/origin/<branch>` written
  out, or says to fetch first when that ref is missing. Verify with tests for:
  - `-f`/`--force`/`+ref`/`--mirror`/`--force-if-includes` alone;
  - a bare lease, a lease with no SHA, an abbreviated SHA, and a ref as the expected value;
  - another remote or a URL;
  - an extra option or refspec;
  - each fix's exact command text.
- [ ] 1.4 Check the checked-out branch, and the throwaway exemption (design D3 steps 1, 3 and 4). Verify with tests for:
  - another branch than the checked-out one, plain and as `HEAD:<other>`;
  - `-C <dir>` read from that directory;
  - `infra-probe-*` allowed in any shape;
  - `spike-*` and `bakeoff-*` judged;
  - an `origin` that isn't on github.com, refused.

## 2. Checking against GitHub

- [ ] 2.1 Add `read_push_target(repository, branch)`: one `gh api graphql` read (design's query), with
  `REVIEW_LOOKUP_TIMEOUT_SECONDS`, cached per process. Every failure is a refusal naming what couldn't be read
  (design D4). Verify with tests, stubbing `gh` on PATH, for: no `gh`, a non-zero exit, a timeout, non-JSON, and no
  `repository`.
- [ ] 2.2 Judge the answer (design D3 step 6): the default branch, protection (`rules` or `branchProtectionRule`), an
  open pull request from the same repository, and the tip equal to the lease. Each has its own refusal and fix.
  Verify with tests, using the 2026-12-01 payloads, for:
  - the allowed push;
  - `main`, and a renamed default branch;
  - a release-please branch and a Dependabot branch;
  - no pull request, and a pull request only from a fork;
  - a missing ref;
  - a stale lease, whose fix names `git log <sha>..origin/<branch>`.
- [ ] 2.3 Wire the rule into `shell_decisions`, so nested and chained commands are judged too, and the PowerShell tool
  is judged as Bash. Verify with tests through `run_claude_pre_tool_use` payloads: a refused force in a `&&` chain and
  in `bash -c`, and an ordinary push still answering nothing.

## 3. The grant

- [ ] 3.1 Add `grantable_push` and grant through it in `run_claude_pre_tool_use` (design D5): Bash only, plain shell
  text, the allowed shape, no refusal, a reviewed guard, and never for the throwaway exemption. Verify with tests for:
  - the grant and its reason text;
  - no grant with the guard edited, through PowerShell, in a chain, with `$(...)`, or with an environment prefix;
  - no grant in `infra-probe-*`.
- [ ] 3.2 Document the grant in "What the guard grants". In "Throwaway repositories", say a force-push is free only in
  `infra-probe-*`. Say what the rule can't see (config refspecs, aliases), and that git's own lease still guards the
  race. Verify the docs tests pass and that each command the docs show is the shape the parser accepts (a test that
  reads the documented command).

## 4. Integration

- [ ] 4.1 Run `uv run scripts/check.py` (ruff, mypy --strict, the full suite) and verify it passes.
- [ ] 4.2 Write the exact lines to change in `~/.claude-troupe/skills/worker/SKILL.md` and
  `~/.claude-troupe/skills/orchestrator/SKILL.md` (outside the repository) into the PR description, and send them to
  the orchestrator for the owner. Verify the message was sent.

## Workflow follow-up

- Draft PR `Closes #452`. Act on Claude's review, then mark ready.
- After merge (the guard on `origin/main` now matches), test it in a worker. Fold a commit on a PR branch, run the
  allowed lease push, and report whether any prompt appeared. If a prompt does appear, it's an `ask` rule in the
  person's settings or auto mode, which are the owner's to change.
- Deliver the guard to troupe-run/troupe and troupe-run/website through the usual delivery plan, with the owner's
  approval.
- Archive on the branch before merging.
