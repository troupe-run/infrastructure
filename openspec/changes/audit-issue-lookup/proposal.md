# Proposal: find the dependency report issue without the search index

## Why

`scripts/quality_audit.py` finds its open "Dependency advisories" issue with
`gh issue list --state open --label dependencies --search 'in:title "Dependency advisories"'`. That goes through
GitHub's search API, whose index lags behind writes. A run soon after the issue opens can miss it and open a second
one, which is how website opened the duplicate website#11 (#482). Dropping `--search` isn't enough: with gh 2.106.1,
`GH_DEBUG=api` shows `gh issue list --label dependencies` alone sends a GraphQL `search(query: "label:dependencies
repo:… is:issue is:open")` too.

## What Changes

- The report finds its issue by reading GitHub's REST issues list
  (`GET /repos/<repo>/issues?state=open&labels=dependencies&per_page=100`, every page), which reads issues directly,
  not the search index. It skips pull requests (Dependabot's carry the `dependencies` label and that list returns
  them), keeps exactly the title "Dependency advisories", and takes the lowest number, as now.
- A test runs the report twice against a fake `gh` that remembers the issue it created: the first run opens it, and
  the second edits that same issue and opens none. Tests also pin that pull requests and other titles are skipped
  and that every page is read.
- No new label, stored number or workflow permission: the workflow's `issues: write` token already reads the list.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `quality-gates`: "Advisories no gate blocks on are reported weekly" gains a scenario: a second run straight after
  the first finds the issue the first opened, because the lookup doesn't depend on a search index.

## Impact

- `scripts/quality_audit.py` (`GhIssues.find_open`) and `scripts/tests/test_guard_quality_audit.py`.
- `quality_audit.py` is a delivered file (`tofu/guard_delivery.tf`), so this change's plan delivers it to troupe and
  website once the owner approves it. Their weekly reports then use the new lookup. No other `tofu/` change.
- No edits to CLAUDE.md, README.md or `docs/` (infrastructure#480 is editing them); none are needed.
