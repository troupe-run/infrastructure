# Design: find the dependency report issue without the search index

## Context

See proposal.md, "Why". `GhIssues` in `scripts/quality_audit.py` is the only code that talks to GitHub for the weekly
report: `find_open`, `create`, `edit` and `close`, each a `gh` process with `-R <repository>`. `upkeep()` takes any
`IssueTracker` and is already tested with an in-memory fake. The workflow (`.github/workflows/dependency-report.yml`)
gives the job `GITHUB_TOKEN` with `contents: read` and `issues: write`. The file is delivered to troupe and website.

Checked on 2026-12-05 with gh 2.106.1 and `GH_DEBUG=api`: `gh issue list -R troupe-run/infrastructure --state open
--label dependencies` sends a GraphQL `search(query: "label:dependencies repo:… is:issue is:open")`. So any form of
`gh issue list` with a label filter reads the search index.

## Goals / Non-Goals

**Goals:** a lookup that sees an issue as soon as GitHub has created it; a test of two runs in a row.

**Non-Goals:** changing how the issue is created, edited or closed, its title or label; cleaning up a duplicate if
one already exists (none has; the lowest number still wins, as today).

## Decisions

### D1. Read the REST issues list, filtered by label

`find_open` runs `gh api --paginate --slurp "repos/<repository>/issues?state=open&labels=dependencies&per_page=100"`.
The REST list reads the repository's issues directly; GitHub documents only its search endpoints as index-backed.
website fixed website#11 the same way ("Fixed by listing issues instead"), so both repositories use one approach.
The run drops every entry with a `pull_request` key (the REST list includes pull requests, and Dependabot's carry
`dependencies`), keeps entries whose title is exactly "Dependency advisories", and returns the lowest number.

`--paginate --slurp` returns one JSON array of pages, which the script flattens, so a repository with more than 100
open `dependencies` issues and pull requests is still read in full. `gh api` takes no `-R`, so the path names the
repository, and `GhIssues._run` (which appends `-R`) isn't used for this call.

Alternatives:
- **`gh issue list --label` without `--search`.** Rejected: it's still a search query (Context).
- **GraphQL `repository.issues(labels:, states: OPEN)`.** Also reads issues directly and excludes pull requests, but
  needs a hand-written query and cursor loop. The REST list does the same with gh's own pagination.
- **A stored issue number.** Needs somewhere to write it back: a repository variable needs `variables: write`, a
  committed file needs a commit on `main` each time the issue opens, and either goes stale when someone closes the
  issue by hand, so it still needs a lookup to check it. Rejected as more permission and more state for no gain.
- **A dedicated label.** Doesn't help on its own (a label filter through `gh issue list` is still search), and
  changing the label would orphan the open report issue in each repository for a run.

### D2. A fake `gh` that remembers, for the two-run test

The existing fake `gh` answers `issue list` with fixed JSON. The new test's fake keeps the issues it has created in
a JSON file beside it: `issue create` appends one and prints its URL, and `api repos/…/issues…` prints the open ones
in the REST shape (a list of pages, since the call uses `--slurp`), with a pull request and an issue of another
title mixed in. Running `report`'s upkeep twice with advisories must log one `issue create` then one `issue edit` of
the created number. A fake that only answered from fixed data couldn't fail when the lookup misses a new issue; this
one does, because the second run sees only what the first created.

## Risks / Trade-offs

- [The REST list is eventually consistent in some edge case we haven't seen] → It's the same route website's fix
  uses, and GitHub documents only search as lagging. If a duplicate ever appears, the lowest number still wins and
  the extra one is visible on the board.
- [`--slurp` needs gh 2.48 or later] → GitHub's runners ship current gh (2.106.1 locally); the report runs only there.

## Migration Plan

Merge, then the owner approves the plan that delivers `scripts/quality_audit.py` to troupe and website. The next
weekly run in each repository uses the new lookup and finds the existing issue, if any (same title and label).
Rollback is reverting the commit and delivering again.
