# Design

## Context

See proposal.md for why. Every repository here was created by hand and then adopted with `import` blocks
(`tofu/imports.tf`). This is the first one OpenTofu creates. The repository module (`tofu/modules/repository/`) declares
a repository's settings, Actions permissions, Dependabot alerts and security updates, labels and `main` ruleset. It
has no first commit, so a repository created through it would start empty, with no `main`.

Several lists have to name every managed repository, and `scripts/check.py` holds some of them to
`tofu/repositories.tf`: the release milestones (spec: milestones), the Dependabot labels' repositories (spec: labels),
and the out-of-band records `scripts/oob.py` reads (`oob/*.json`). Others are by hand: the Apps' repositories in
`oob/README.md` (spec: teams-and-access) and the contributing guide's licence table (spec: org-profile).

Two existing requirements limit what a new repository can require at first:
- the guard is delivered only once a repository's `main` holds `openspec/`, a `scripts/check.py` and contributor docs
  (spec: guard-delivery, "A repository receives the guard only once it can run it"). Claude's review workflow is
  delivered with the guard, so the review waits too;
- a queue is on only once every check a repository requires reports on merge groups (spec: rulesets).

## Goals / Non-Goals

**Goals:**
- `troupe-run/claude-plugins` exists, public, created by an approved apply, and its `main` is protected from its first
  commit: changed only through pull requests merged by rebase through a queue, with a DCO sign-off.
- It's declared like the other repositories, and every list that names the managed repositories names it, so drift
  shows in the plan or the out-of-band check.
- Nothing personal goes into it: no paths, accounts or emails in its settings or its first commit.

**Non-Goals:**
- Any plugin, skill or marketplace manifest (#489).
- Delivering the guard, Claude's review, the quality gates, Dependabot's configuration or auto-merge to it, and
  requiring their checks. These need the repository's own files first (D2), and come in the follow-up issue.
- Coverage and mutation testing. The marketplace holds JSON and Markdown, not code to mutate, so it isn't added to
  `scripts/mutation.json` (D7).

## Decisions

### D1. OpenTofu creates the repository through the module, with a first commit

A new `module "repo_claude_plugins"` in `tofu/repositories.tf`, with no `import` block, so the apply creates it. The
module gains two optional variables used only when GitHub creates a repository: `auto_init` (default `false`) and
`license_template` (default `null`). claude-plugins sets `auto_init = true` and `license_template = "apache-2.0"`, so
GitHub's first commit on `main` holds the Apache-2.0 `LICENSE` and a README with the name and description. With the
defaults, the existing repositories plan no change.

Neither attribute forces a replacement in the provider (`integrations/github` 6.x declares both without `ForceNew`),
and both are only read on create, so a later edit to either is a no-op on GitHub. GitHub writes the README from the
repository's name and description, which hold nothing personal.

- **Why a first commit:** the ruleset lets the owner bypass only through a pull request, and a pull request needs a
  `main` to target. Without a first commit, only the App could start `main`, and that would mean declaring a file
  OpenTofu then manages forever.
- **Alternative: the owner creates it by hand (`gh repo create`) and an `import` block adopts it**, as for every other
  repository. Kept as the fallback (Risks), not the plan: the owner asked for it to be created through OpenTofu, and an
  approved plan is a better record than a hand step.
- **Alternative: `github_repository_file` resources for the first files.** Rejected: OpenTofu would then own files that
  belong to the repository's own pull requests.

### D2. Two steps: protect now, govern once it can run the guard

This change creates and protects the repository. A follow-up issue (filed with this change, on the board, blocking
#489) covers the rest:
1. a bootstrap pull request in claude-plugins: `openspec/`, a `scripts/check.py` that validates
   `.claude-plugin/marketplace.json` and each skill's frontmatter, a CI `check` that runs on pull requests and merge
   groups, and contributor docs;
2. then a change here that adds it to the guard's targets and the review's repositories, requires `check`,
   `guard (workflow rules)` and `claude review completed` alongside `DCO`, and adds it to auto-merge and Dependabot
   (github-actions).

- **Why:** a required check that never reports blocks every pull request until the owner bypasses it, and the guard
  can't be delivered to a repository without `openspec/` and `scripts/check.py` (spec: guard-delivery). Until the
  follow-up lands, the owner merges claude-plugins pull requests through the queue with `DCO` as the only gate, which
  matches what the repository holds: a licence and a README.
- **Alternative: do it all here**, seeding `openspec/`, `check.py` and CI from OpenTofu and delivering the guard in
  the same apply. Rejected: infrastructure would write product files it must then stop managing, and those first
  files would never go through a pull request or a review.

### D3. DCO, like troupe and infrastructure

claude-plugins requires the `DCO` check, posted by the DCO App (integration 1861), declared in
`tofu/required-checks.json`. It's org-written tooling under Apache-2.0, like troupe and infrastructure. website is the
only repository without a sign-off, because its contributions come under its own licences (owner, 2026-10-16).
Auto-merge already asks for a sign-off exactly where `main`'s rules require `DCO` (website-automerge-no-signoff), so
when auto-merge reaches it in the follow-up, there's no second setting to add.

The DCO App is installed on selected repositories, so the owner adds claude-plugins to its installation after the
apply. Until then `DCO` never reports and nothing merges, which is safe: the repository has nothing to merge yet.

### D4. The queue is on from the start, sized like website's

`DCO` reports on merge groups: it's required in infrastructure, whose queue is on. So `merge_queue = true` meets the
rule that a queue is on only when every required check reports there, and auto-merge is allowed with it, so
`gh pr merge` queues rather than failing. claude-plugins takes the module's default limits, 5 entries at once and a
60-minute wait, like website's: its CI, when it comes, has no macOS legs behind troupe's. The follow-up revisits this
if its CI does have them.

### D5. Settings: like website's, with projects on

Issues and Actions on (the follow-up's CI needs Actions), discussions off (troupe has the org's only discussions),
wiki off, projects on so the troupe roadmap board shows on the repository. Rebase only, branches deleted on merge, the
module's defaults. `app_bypass_id` is the infrastructure App's, as in troupe and website, so the follow-up's guard
delivery can push to `main` (the App already holds org administration, so this adds no trust). No homepage. Topics
`claude-code` and `claude-code-plugins`.

### D6. Labels: the shared sets, no Dependabot labels yet

GitHub's defaults, the workflow's labels and the kinds of work. `tofu/labels/dependabot.json` lists it with no
ecosystems, so it gets no `dependencies` label until it has a dependency file (spec: labels). The follow-up adds
`github-actions` with its CI. No capability labels: those are troupe's.

### D7. Out-of-band records and hand steps

The provider can't manage these, so they're recorded in `oob/` and checked by `scripts/oob.py`:
- `projects.json`: the board is linked to claude-plugins. The owner runs
  `gh project link 1 --owner troupe-run --repo troupe-run/claude-plugins` after the apply (the guard leaves it to the
  owner).
- `code-security.json`: attached to "troupe-run baseline" with its dependency graph on. The configuration is the
  default for new public repositories, so GitHub attaches it on creation. It also turns on private vulnerability
  reporting, recorded in `private-vulnerability-reporting.json`.
- `repository-features.json`: pull requests on, Sponsorships off.
- `oob/README.md`'s table of the Apps' repositories: the infrastructure App and dco gain claude-plugins, confirmed by
  the owner. No other App gets it in this change: review, merge, dependabot and dispatch come with the follow-up.

It isn't added to `scripts/mutation.json` (no code to mutate) or to the guard's targets (D2).

### D8. The contributing guide gains a row

`org-profile/CONTRIBUTING.md`'s licence table: `claude-plugins | Apache-2.0 | DCO`. The App writes it to `.github` in
the same apply.

## Risks / Trade-offs

- **The infrastructure App may not be able to create the repository, or may not get access to it.** GitHub's docs list
  `Administration: write` (which the App has) for `POST /orgs/{org}/repos` with an installation token, but say that an
  App is given access to repositories it creates only for the narrower "Repository creation" permission. The App is
  installed on selected repositories. So the apply may create the repository and then fail on its ruleset, labels and
  settings with a 404. Recovery: the owner adds claude-plugins to the App's installation and approves another apply,
  which carries on from the state. If creation itself is refused (403), the owner creates the repository by hand with
  the same name, description and licence, and a follow-up commit adds an `import` block (D1's alternative). Either
  way, the plan the owner approves says what was tried, and the PR records which happened.
- **The out-of-band check is red until the owner's hand steps are done.** `oob/` names claude-plugins from the merge,
  so the drift job fails on a repository that doesn't exist until the apply, and on an unlinked board until the owner
  links it. The PR lists the steps in order, so the owner can do them straight after the apply.
- **Until the follow-up, its pull requests have no guard, review or CI.** Only the owner merges there, and it holds
  only a licence and a README until the follow-up's bootstrap pull request.
- **It gets the release milestones**, as every managed repository does (spec: milestones). That's 21 milestones on a
  repository that has no releases of its own. That's intended: an issue there is filed under the troupe release it
  serves.

## Owner's decisions (2026-12-06)

The owner chose the recommended option on each open point (relayed through the orchestrator):
1. **DCO:** required, like troupe and infrastructure (D3).
2. **Staging:** two steps. This change creates and protects the repository with `DCO` as its only required check, and
   a follow-up issue on the board, blocking #489, covers the bootstrap pull request and the change here that delivers
   the guard and review, adds auto-merge and requires the full checks (D2).
3. **Quality delivery:** the guard's quality-gate measures on (they come with the guard's files in the follow-up);
   coverage and mutation testing off (D7).
4. **Licence:** Apache-2.0, from GitHub's template on the first commit (D1).
