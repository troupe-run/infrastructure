# Proposal

## Why

troupe-run/claude-plugins, the org's Claude Code plugin marketplace, was adopted by #488 with `DCO` as its only
required check, because it couldn't yet run the guard, a CI check or Claude's review. Its bootstrap pull request
(troupe-run/claude-plugins#2, merged as 2f14297) gave it `openspec/`, a `scripts/check.py` that validates the
catalogue, a CI workflow whose `check` job runs on pull requests and merge groups, and contributor docs. It can now
run the guard, so it's governed like troupe and website, before the plugins themselves arrive (#489, blocked by
this; #494, step 2 of 2).

## What Changes

- **claude-plugins receives the guard.** It joins `guard_targets` (`tofu/guard_delivery.tf`), so the App delivers
  the guard's files to its `main`: the guard and its hooks, `.claude/settings.json`, `guard.yml`, the quality-gate
  measures (`quality_gates.py` and `quality_audit.py`), Claude's review, the Dependabot dispatcher, the
  runner-capacity rerun, and `.github/guard-delivery.json`. Its check needs all of these together: without the
  delivered list, the complexity gate measures `guard.py` itself and fails. It isn't in `scripts/mutation.json`, so
  it gets no mutation report: coverage and mutation testing stay off (owner, 2026-12-06).
- **Claude's review runs there.** claude-plugins joins the review's repositories (`tofu/review.tf`), which sets its
  `CLAUDE_REVIEW_MODEL`.
- **Its required checks** become `check` (its CI job), `guard (workflow rules)` and `claude review completed`
  alongside `DCO` (`tofu/required-checks.json`). Each reports on merge groups, so its queue stays on.
- **Auto-merge judges its pull requests.** A `[repositories.claude-plugins]` table in `auto-merge.toml`, the name in
  `REPOSITORIES` (`scripts/auto_merge.py`), the merge App token's repositories (`auto-merge.yml`), and its
  `AUTO_MERGE` switch (`tofu/auto_merge.tf`).
- **Dependabot keeps its Actions current.** The `github-actions` ecosystem (`tofu/labels/dependabot.json`, which
  also gives it the `dependencies` and `github_actions` labels), its generated `.github/dependabot.yml`, the
  `dependabot/**` branch ruleset, and `DEPENDABOT_REPOSITORIES` in the guard. `dependabot-issues` picks the
  repository up from the labels file; its board step's URL check gains the name.
- **The dispatcher's environment**: a main-only `dependabot-dispatch` environment and `DISPATCH_APP_CLIENT_ID` on
  claude-plugins (`tofu/dependabot_dispatch.tf`).
- **The owner's steps** (`oob/README.md`): install the review, merge and Dependabot issues Apps on claude-plugins,
  widen the review's two org secrets to it, set `DISPATCH_APP_PRIVATE_KEY` in its new environment, and confirm the
  infrastructure App's and dco's installations, which #488 left to confirm. The dispatch App stays on infrastructure
  only.
- **Words that list the governed repositories** say claude-plugins too: the specs below, the specs' Purposes, the
  README and the development workflow doc.

Out of scope: the plugins (#489); coverage and mutation testing; the board, docs, release and test-quality Apps,
none of which claude-plugins uses.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `guard-delivery`: the guard is delivered to troupe, website and claude-plugins.
- `rulesets`: claude-plugins requires `check`, `guard (workflow rules)`, `claude review completed` and `DCO`; its
  queue is on because each of them reports on merge groups; conversation resolution names it.
- `pr-review`: the review runs in, is installed on, and has its secrets and model variable on claude-plugins too.
- `auto-merge`: the evaluator judges claude-plugins's pull requests, and its switch is declared.
- `dependency-updates`: claude-plugins's Dependabot pull requests get issues, its Dependabot runs and pull request
  events reach infrastructure through the dispatcher.
- `dependabot-dispatch-credentials`: claude-plugins has the dispatch environment and client ID variable.
- `dependabot-issue-credentials`: the Dependabot issues App covers claude-plugins.
- `merge-credentials`: the merge App covers claude-plugins.

## Impact

- `tofu/guard_delivery.tf`, `tofu/review.tf`, `tofu/required-checks.json`, `tofu/auto_merge.tf`,
  `tofu/dependabot.tf`, `tofu/dependabot_dispatch.tf`, `tofu/labels/dependabot.json`, a new generated
  `tofu/dependabot/claude-plugins.yml`.
- `auto-merge.toml`, `scripts/auto_merge.py`, `.github/workflows/auto-merge.yml`,
  `.github/workflows/dependabot-issues.yml`, and the tests that hold each.
- Delivered files: `scripts/guard.py` (`DEPENDABOT_REPOSITORIES`) and the comments in `claude-review.yml`,
  `dependabot-dispatch.yml` and `rerun-capacity.yml` that list where they're delivered. Each changes in every
  target: troupe, website and claude-plugins.
- `oob/README.md`, `README.md`, `docs/development-workflow.md`, and the specs' Purposes.
- On GitHub, after the owner's steps and the approved apply: claude-plugins's ruleset requires the four checks, the
  guard's files and `.github/dependabot.yml` land on its `main` as App commits, a `dependabot branches` ruleset,
  the `dependabot-dispatch` environment and two variables are created there, and its two Dependabot labels. troupe
  and website each get a delivery commit for `guard.py` and each changed workflow.
- Before the apply, the owner installs the review App and widens its secrets, or every claude-plugins pull request
  waits on `claude review completed`.
