# Proposal

## Why

On 2026-12-06 a worker couldn't link infrastructure#501 as blocked by a troupe issue: the guard refused the REST
`dependencies/blocked_by` call, and the orchestrator's `gh issue edit --add-blocked-by` didn't reach the other
repository (#503). Nothing in the workflow says how to make a blocked-by link across repositories, and the `blocked-by`
merge gate depends on those links being set.

A probe in two throwaway repositories (gh 2.106.1, 2026-12-06) found that `gh issue edit --add-blocked-by` does work
across repositories when the blocker is written as its issue URL. Only the `owner/repo#m` form is refused, and a pull
request as the target fails as if the issue didn't exist. So the gap is documentation, plus a refusal that doesn't
point at the route that works.

## What Changes

- The workflow docs get a short "Linking issues" section: link a blocker in another repository with
  `gh issue edit <n> -R troupe-run/<repo> --add-blocked-by https://github.com/troupe-run/<other>/issues/<m>` (and
  `--remove-blocked-by` the same way). The `owner/repo#m` form is refused by gh. The blocker must be an issue, never a
  pull request: link the issue the pull request closes. Who may run it: any session, worker or orchestrator, since the
  guard already allows it (owner, 2026-12-06; design D3). The REST dependencies call is named only as the route not
  to use.
- The org guide's "How issues are related" says the same in one line, pointing to that section.
- The guard's refusal of `gh api -X POST .../issues/<n>/dependencies/blocked_by` (and the matching `DELETE`) names the
  `gh issue edit` URL form as its fix, as the existing "one way to do each write" rule already requires for a refused
  endpoint that has an allowed way. The `addBlockedBy`/`removeBlockedBy` mutation refusals name the URL form as well.
- The REST call is not added to the allow-list (owner, 2026-12-06).
- `docs/development-workflow.md` was at its size ceiling, so it's split along a topic line, a slice of #354 (owner,
  2026-12-06): "Working on a pull request", "The merge gates" and "Auto-merge" move whole to a new
  `docs/pull-requests.md`, "From pull request to merge", with "Linking issues" among them. The workflow doc keeps
  links, and its size ceiling is lowered to its new size (design D4).

## Capabilities

### New Capabilities

- `pull-requests`: what happens to a pull request between its review and its merge. It takes nine requirements, word
  for word: the lease push of an agent's own branch (three), the new cross-repository linking one, the `blocked-by`
  gate (three) and the merge queue's re-check (two). It's a slice of #353 (owner, 2026-12-07; design D5).

### Modified Capabilities

- `development-workflow`: the guard's refusal of the REST dependencies write names the `gh issue edit` URL form, and
  the eight existing requirements that move to `pull-requests` are removed from it.
- `org-profile`: the guide says how to link a blocker in another repository (a new requirement).

## Impact

- `docs/development-workflow.md` (three sections out, a section of links in, the `gh-allow-list` row's fix wording) and
  the new `docs/pull-requests.md`; `quality-gates.toml`'s ceiling for the workflow doc.
- References to the moved sections: `scripts/auto_merge_queue.py` and `scripts/quality_gates.py` (messages; the
  latter is delivered with the guard's files), README, CLAUDE.md.
- `org-profile/CONTRIBUTING.md`, delivered to troupe-run/.github by the plan the owner approves.
- `scripts/guard.py` (`GH_API_EQUIVALENTS`, `GH_MUTATION_EQUIVALENTS`) and its tests. The guard's files are copied to
  troupe and the website (`guard_targets`), so this reaches them by a delivery.
- `docs/standard-changes.md` already uses the URL form for its cross-repository link, so it doesn't change.
