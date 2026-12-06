# Proposal

## Why

The owner decided on 2026-12-05 that the agent skills used to work on troupe-run are managed in one place, as Claude
Code plugins in an org marketplace. Each repository then enables the plugins it uses in its own
`.claude/settings.json` (#488). The marketplace needs a repository: `troupe-run/claude-plugins`, public, holding
`.claude-plugin/marketplace.json`. Every active repository in the org is declared here, so it's declared and
protected here like the others. The plugins themselves are #489, which comes later.

## What Changes

- **A new managed repository, `claude-plugins`**, created empty by the owner and adopted through the repository
  module with `import` blocks (owner, 2026-12-06), with the same
  settings as the other repositories that take pull requests: public, rebase merges only, branches deleted on merge,
  no wiki, issues and Actions on, projects on so the troupe roadmap board shows there. GitHub's licence template gives it
  the Apache-2.0 `LICENSE`, the licence troupe and infrastructure use.
- **Its labels**: GitHub's defaults, the workflow's labels and the kinds of work, as every repository has. It has no
  Dependabot ecosystem yet, so it has no Dependabot labels.
- **Its `main` is protected** by the `protect main` ruleset: pull requests only, rebase only, no force-push or
  deletion, every review conversation resolved, owners bypassing only through a pull request, and the infrastructure
  App allowed to push so a later change can deliver the guard.
- **It takes a DCO sign-off**, like troupe and infrastructure: `DCO` is its one required check for now. The DCO App
  reports on merge groups, so its **rebase-only merge queue is on** from the start, with auto-merge allowed so
  `gh pr merge` queues.
- **Its other checks wait for a follow-up.** The guard, Claude's review and a `check` that validates the manifest and
  each skill's frontmatter need files that a new repository doesn't have yet (`openspec/`, `scripts/check.py`, its
  CI). Requiring them now would leave every pull request waiting on a check that never reports. A follow-up issue
  covers the bootstrap pull request there, then the change here that delivers the guard and review to it and requires
  `check`, `guard (workflow rules)` and `claude review completed`.
- **What OpenTofu can't manage is declared out of band**: the board link (`oob/projects.json`), private vulnerability
  reporting, pull requests on and Sponsorships off, the code security configuration it's attached to, and which Apps
  are installed on it (dco and the infrastructure App).
- **The contributing guide's licence table** gains a row: claude-plugins, Apache-2.0, DCO.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repositories`: the managed repositories include `claude-plugins`, with discussions off; it
  is licensed Apache-2.0, as troupe and infrastructure are.
- `rulesets`: `claude-plugins` requires DCO, and nothing else until it can run its other checks, and merges through a
  queue sized like website's.

The contributing guide's new row falls under org-profile's existing requirement that the guide's sign-off cases match
each repository's required checks, which the check enforces, so org-profile's spec doesn't change.

## Impact

- `tofu/repositories.tf` (a new module call), `tofu/imports.tf` (its adoption), `tofu/required-checks.json`,
  `tofu/labels/dependabot.json`, `tofu/milestones.json`, and the App-token steps in `.github/workflows/tofu.yml` that
  name the managed repositories.
- `oob/projects.json`, `oob/private-vulnerability-reporting.json`, `oob/repository-features.json`,
  `oob/code-security.json`, `oob/README.md` (the Apps' repositories), and the tests that read them.
- `org-profile/CONTRIBUTING.md`, written to `.github` by the App.
- The owner creates the empty repository and adds it to the infrastructure App's and dco's installations before the
  plan, links the board, and approves the plan and the apply.
- No change to troupe, website or infrastructure's own settings, and nothing personal goes into the new repository.
