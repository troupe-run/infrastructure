# Design

## Context

`auto-merge.yml` mints a `troupe-run-merge` token and `scripts/auto_merge.py` queues each pull request that passes the
safe-PR rule. After that, the merge queue builds the group, runs the checks, and merges it into `main` as the account
that queued it, so the pull request's `mergedBy` is `app/troupe-run-merge`. At that point GitHub closes the issues in
the pull request's `closingIssuesReferences`, but only if the merger can close them. The App's installation has
"Issues: read", so nothing closes and nothing reports an error (finding on #550).

The token's permissions must equal the App's declared permissions in `oob/app-installations.json`:
`test_auto_merge_workflow.py` holds the two together (#238). The daily oob job on `main` checks the declaration
against the installation.

## Goals / Non-Goals

**Goals:**
- A pull request the App queued closes the issues it names, the same way one the owner queued does.
- The declaration, the token, the spec and the docs say the same thing.

**Non-Goals:**
- Closing issues from `auto_merge.py` itself. GitHub already does it on the merge once the App can.
- Changing which pull requests auto-merge queues, or anything else about the App.
- Reopening or re-closing the issues already closed by hand. They're closed, and their after-merge comments record the
  pull request.

## Decisions

**D1. Give the installation "Issues: read and write", rather than closing issues in a workflow.** Owner decision,
2026-12-10 (option A on #550). The other options were: (B) a post-merge step that closes the issues with a different
App, which keeps the merge App narrow but adds code and a second key to the `auto-merge` environment; (C) keep closing
issues by hand. With A, GitHub's own closing does the work, attributed to the pull request (`ClosedEvent.closer`).
The cost is that a token minted for the App can also edit, label, comment on and close issues in the four
repositories. The token is minted only in infrastructure's main-only `auto-merge` environment, which already gives it
contents and pull-request writes.

**D2. The token asks for `issues: write` too, and the owner changes the App before the merge.** The token test holds
the token's permissions equal to the declaration, so the token asks for write. What lets GitHub close the issue is
the installation's permission, not the token's. GitHub refuses to mint a token that asks for a permission the
installation lacks, so if this merged first, every auto-merge run would fail until the App changed. So the order is:
1. In the org's settings (GitHub Apps → `troupe-run-merge` → App settings → Permissions & events), set Repository
   permissions → Issues to "Read and write" and save.
2. Accept the new permission on the installation: in the org's settings, under GitHub Apps → Installed GitHub Apps,
   open `troupe-run-merge` (Configure), and accept the permission request.
3. Queue this pull request.

Between steps 1–2 and step 3, the oob job reports `issues: write` against the declared `read`. That report is expected,
and the merge clears it. Until the merge, the old token still asks for read, which the installation also grants.

**D3. Proof is an auto-merged pull request whose issue names it as closer.** After the merge, the next pull request
auto-merge queues with a `Closes #n` (troupe or website) is checked:

```bash
gh api graphql -f query='query{repository(owner:"troupe-run",name:"<repo>"){issue(number:<n>){state timelineItems(itemTypes:[CLOSED_EVENT],last:1){nodes{... on ClosedEvent{actor{login} closer{... on PullRequest{number mergedBy{login}}}}}}}}}'
```

It passes when the issue is closed and `closer` is that pull request with `mergedBy` `troupe-run-merge`. The result
goes on #550. If no auto-merged pull request is due, the coordinator brings a small one to the owner to queue.

## Risks / Trade-offs

- **The rule is inferred from data.** GitHub's docs state the "merger can close the issue" condition for cross-repository
  links. Within a repository it's inferred from the data: 11 App-queued merges closed nothing and every owner-queued
  merge closed its issue. D3's check is what proves it. If it fails, the next step is option B, in a new issue that names #550 (#550 closes
  on this change's merge).
- **A broader token.** Mitigated as in D1. The safe-PR rule and the evaluator are unchanged, and nothing in
  `auto_merge.py` writes issues.
- **A drift window.** Between the App change and the merge, D2.
