# Design

## Context

#503 records a failed link: a worker's REST call to `repos/.../issues/<n>/dependencies/blocked_by` was refused by the
guard (`gh-allow-list`), and the orchestrator's `gh issue edit --add-blocked-by` "couldn't reach across
repositories". The owner then let the orchestrator make the REST call.

Probe, 2026-12-06, gh 2.106.1, in `troupe-run/infra-probe-xrepo-blocked-a` and `-b` (both deleted afterwards):

| Command | Result |
|---|---|
| `gh issue edit 1 -R …-a --add-blocked-by https://github.com/troupe-run/…-b/issues/1` | linked |
| `gh issue edit 1 -R …-a --remove-blocked-by https://github.com/troupe-run/…-b/issues/1` | unlinked |
| `gh issue edit 1 -R …-a --add-blocked-by troupe-run/…-b#1` | refused by gh: `invalid issue format` |
| `--add-blocked-by …-b/pull/3` or `…-b/issues/3`, where #3 is a pull request | `Could not resolve to an Issue with the number of 3` |
| `gh issue edit 1 -R …-a --add-blocked-by 2` (same repository) | linked |
| `gh api -X POST repos/…-a/issues/1/dependencies/blocked_by -F issue_id=<id of …-b#2>` | linked (exempt in a probe) |

The guard, judging a live repository offline (`guard.gh_decision`): the `gh issue edit` URL form, add and remove, is
allowed; `gh api repos/troupe-run/troupe/issues/656 --jq .id` is allowed; the REST `POST` is refused by
`gh-allow-list`, and its fix says to ask the owner or add it to the list.

So the 2026-12-06 failure was most likely the `owner/repo#m` form, or a pull request as the target. "Could not
resolve to an Issue" is the message for both a missing issue and a pull request, which reads like a repository
limit.

## Goals / Non-Goals

**Goals:** one documented way to make a blocked-by link across repositories, which any session can run; a refusal of
the REST route that points at it.

**Non-Goals:** changing the `blocked-by` merge gate; allowing the REST write; documenting the GraphQL route (refused,
as every everyday mutation is).

## Decisions

### D1. The `gh issue edit` URL form is the one way

It is gh's command for the write, it already works across repositories, and the guard already allows it. That fits
"each everyday gh write has one way to do it": the REST endpoint is another way to the same write, so it stays
refused, like the review-reply `replies` endpoint.

### D2. The refusal of the REST write names the URL form

`GH_API_EQUIVALENTS` gets `POST repos/{owner}/{repo}/issues/{n}/dependencies/blocked_by` →
`gh issue edit {n} -R {owner}/{repo} --add-blocked-by <issue URL>`, and
`DELETE …/dependencies/blocked_by/{id}` → `--remove-blocked-by <issue URL>`. The blocker can't be filled in:
the REST call names it by its internal `issue_id`, not its number. The existing requirement already says a refused
endpoint with an allowed way names that way, so this closes a gap in it rather than adding a rule. The
`addBlockedBy`/`removeBlockedBy` mutation fixes name a second command beside the number form:
`gh issue edit <n> -R <owner>/<repo> --add-blocked-by <issue URL>` (or `--remove-blocked-by`).

### D3. Who may run it: anyone (owner, 2026-12-06)

The owner had agreed earlier on 2026-12-06 that the orchestrator may make the REST call. After the probe, the owner
decided (through the orchestrator): no change to what the guard allows; the `gh issue edit` URL form (add and remove)
is the one route for a link across repositories, and anyone, worker or orchestrator, may run it; the REST
dependencies call is mentioned only as the route not to use; the `addBlockedBy` refusal's fix names the URL form.
This replaces the "orchestrator runs REST" arrangement. D2's fix text for the REST endpoint is the same kind of
change as the `addBlockedBy` one: it changes a refusal's message, not what's allowed.

### D4. Where it's written

The workflow doc was at its size ceiling (109,566 of 109,568 bytes), so any addition failed the size gate. The owner
decided (2026-12-06, through the orchestrator) on a clean split along a topic line, as a slice of #354, rather than a
raise: a new `docs/pull-requests.md`, "From pull request to merge", takes "Working on a pull request", "The merge
gates" and "Auto-merge", moved whole and unchanged, with the new "Linking issues" section between the first two,
since the `blocked-by` check is one of the gates. An "issues" doc was considered and dropped: the workflow doc has
almost nothing about issues (types, labels, the board and relationships are in the org guide), so it would shrink
nothing. "Claude's review" stays for a later slice: it's named in about 20 live places, the delivered guard's
messages among them.

The workflow doc keeps a short "Pull requests and merging" section of links. Its `[size.allow]` ceiling is lowered to
its new size rounded up to the next KiB (owner). Every live reference follows the move: the in-doc cross-references
both ways, `scripts/auto_merge_queue.py`'s and `scripts/quality_gates.py`'s messages, README, CLAUDE.md, and the org
guide's new link. Archived changes keep their old references. No spec names the workflow doc for a moved section
(the ones that name it are about "Claude's review"). The org guide gets one sentence under "Blocked by".
`docs/standard-changes.md` already uses the URL form and is left as it is.

### D5. The spec splits too (owner, 2026-12-07)

Archiving merged this change's deltas into `openspec/specs/development-workflow/spec.md`, taking it to 117,127 bytes,
over its 116,736 ceiling. Options put to the owner: raise the ceiling, split the spec like the doc, or move only the
blocked-by requirements. The owner chose the split, a slice of #353: a new `pull-requests` capability takes nine
requirements, word for word. Those are the lease push of an agent's own branch (three), the new linking requirement,
the `blocked-by` gate (three) and the merge queue's re-check (two). The doc's other two topics already have specs
(`quality-gates`, `auto-merge`), and the review's requirements stay, as "Claude's review" stayed in the doc. The
eight existing requirements are REMOVED from `development-workflow` (Reason: moved; Migration: none) and ADDED to
`pull-requests`. Each is checked byte-identical after the archive's sync. The `development-workflow` spec's ceiling
is lowered to its new size rounded up to the next KiB (owner). Citations that name the spec for the moved behaviour
follow: `scripts/guard.py`'s force-push section, the force-push and blocked-by tests' headers, and the workflow doc's
opening line.

## Risks / Trade-offs

- [gh changes how it resolves URLs] → The section names the gh version probed. The refusal's fix is a fixed string,
  so it can't go stale silently either way; a probe re-run is cheap.
- [The guard files are copied to troupe and the website] → The change reaches them only by a delivery the owner
  approves, as every guard change does.
- [The org guide reaches troupe-run/.github only by an applied plan] → Normal for `org-profile/`.
