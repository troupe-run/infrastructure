# Proposal

## Why

When `claude review completed` fails because the review didn't read every changed source and test file, the
workflow doc and the check's own message both say the owner "may review it by hand and bypass the rules", but
neither names the command. On infrastructure#602 (2026-12-17) the owner's armed auto-merge just sat BLOCKED until
they found `gh pr merge 602 --rebase --admin`. #280 first asked for coverage to carry forward across a pull
request's runs. The owner decided (2026-12-17) to keep the gate as it is, given the evidence on #280 (30 coverage
failures in 849 review attempts; neither carry-forward nor a single-run "never opened" rule would have saved the
three bypasses). So what's left is documenting the route.

## What Changes

- `docs/development-workflow.md`, "Claude's review": after a coverage failure, the owner may review the pull
  request by hand and merge it past the failed check with `gh pr merge <n> -R troupe-run/<repo> --rebase --admin`.
  The route is owner-only: the guard refuses it to agents (`owner-only`). An armed auto-merge, or a pull request
  waiting for the queue, stays BLOCKED on the failed check until then. Drop the sentence promising that #280 will
  carry coverage across runs: each run still reads all of the code again.
- `.github/workflows/claude-review.yml`: the coverage failure's message names the same command, with the pull
  request's number and repository filled in, and says auto-merge stays blocked until then.
- A test pins that message.

The gate itself is unchanged: what it measures, what fails it, and what warns.

## Capabilities

### New Capabilities

### Modified Capabilities
- `pr-review`: adds "A coverage failure names the owner's route past it". The gate's own requirement is
  unchanged.

## Impact

- `.github/workflows/claude-review.yml` is delivered to troupe, website and claude-plugins (`guard_targets`), so
  this change reaches them through a delivery plan the owner approves.
- `docs/development-workflow.md`, `scripts/tests/test_claude_review_owner_route.py` (new) and `test_claude_review_workflow.py`, `openspec/specs/pr-review`.
