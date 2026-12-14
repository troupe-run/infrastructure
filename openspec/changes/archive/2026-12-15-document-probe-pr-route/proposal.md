# Proposal

Issue: #559.

## Why

troupe's CI runs no legs on a draft, so a failure only Windows shows can't be reproduced on a draft, or on a local
machine. For the troupe#775/#777/#779 flake hunt the owner agreed (2026-12-13) to a **probe pull request**,
troupe-run/troupe#782: a throwaway pull request marked ready at once so the Windows legs ran, read, and closed
unmerged. That breaks the rule that a pull request is marked ready only once its review is clean, and nothing
documents it, so the next session can't tell it's allowed.

## What Changes

- **`docs/pull-requests.md` gains "A probe pull request"**: when one is allowed, what it is (a `probe-<topic>`
  branch with its own OpenSpec change, a description that says never to merge and closes no issue), who opens it (the
  owner, since `pr-closes-issue` refuses an agent's `gh pr create` that closes no issue), what the agent then does
  (push, `gh pr ready`, read the run, record what it showed), how it ends (the agent closes it unmerged and deletes
  its branch, an exception only for a probe the owner opened; design D5), and that
  it never merges or queues. troupe#782 is the worked example.
- **It says why not another route**: a throwaway repository tests GitHub's behaviour, not a product's tests on its own
  CI, and `gh workflow run` (which the guard allows, behind a permission prompt) has nothing to run, since troupe's CI
  has no `workflow_dispatch` trigger and adding one changes `.github/`, a protected path (design D2).
- **The ready-once-clean paragraph** in `docs/development-workflow.md` points to the new section as its one
  exception.
- **The pull-requests spec gains a requirement** for the probe pull request.

Out of scope:
- Any guard change. Every command the route uses is already allowed or already refused as the section describes.
- A `workflow_dispatch` trigger in troupe's CI (design D2).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pull-requests`: an ADDED requirement, "A probe pull request is marked ready at once and never merged", the one
  exception to development-workflow's "A pull request opens as a draft and is marked ready once its review is clean".
  It goes in pull-requests, not development-workflow, which is near its size ceiling (design D1).

## Impact

- `docs/pull-requests.md`: a new section. `docs/development-workflow.md`: a pointer from the ready rule.
- `openspec/specs/pull-requests/spec.md` (on archive): one added requirement.
- No guard file changes, so nothing is delivered to troupe, website or claude-plugins.
