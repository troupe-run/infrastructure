# Design

## Context

#488 adopted troupe-run/claude-plugins with `DCO` as its only required check. Its bootstrap
(troupe-run/claude-plugins#2, 2f14297) added what the guard needs to run there (spec: guard-delivery, "A repository
receives the guard only once it can run it"): `openspec/`, `scripts/check.py` with a `--delivery` entry point,
`scripts/check-paths.toml`, `quality-gates.toml` without `[coverage]` or `[mutation]`, and `.github/workflows/ci.yml`
(workflow `CI`, job `check`, on non-draft pull requests and merge groups, never on push). This change is step 2 of
#494: everything troupe and website get from here, minus coverage and mutation testing (owner, 2026-12-06).

Every place that names the governed repositories was found by searching for `website` across `tofu/`, `scripts/`,
`.github/workflows/`, `auto-merge.toml`, `oob/` and the specs.

## Goals / Non-Goals

**Goals:** claude-plugins receives the guard and Claude's review, requires `check`, `guard (workflow rules)`,
`claude review completed` and `DCO`, is judged by auto-merge, gets Dependabot's Actions updates with an issue each,
and has the dispatcher's environment; the owner's steps are written down.

**Non-Goals:** the plugins (#489); coverage and mutation testing; the board, docs, release and test-quality Apps,
which nothing in claude-plugins uses.

## Decisions

### D1. Joining `guard_targets` is the whole delivery

`guard_targets` gains `module.repo_claude_plugins.name`, and the delivery's `depends_on` gains the module, so the
App's push waits for the ruleset that lets it in (guard-delivery design D5). Nothing else in `guard_delivery.tf`
changes: every target already gets the guard's files (`quality_gates.py` and `quality_audit.py` among them) and its
generated `.github/guard-delivery.json`. Step 1's worker found that claude-plugins's check needs all of these
together, or its complexity gate measures `guard.py` itself and fails; the delivery writes them in one apply, and
CI's delivery preview (`delivery preview (claude-plugins)`) runs claude-plugins's own `check.py --delivery` on its
`main` with the delivery written over it before anything is applied. That job, on this change's pull request, is
the proof.

### D2. No mutation report, by the one list

claude-plugins isn't added to `scripts/mutation.json`, the one list of repositories that get coverage and mutation
testing (quality-scope design D3), so it receives none of the report's files. A test holds that.

### D3. Required checks: `check`, `guard (workflow rules)`, `claude review completed`, `DCO`

`check` from GitHub Actions is its CI job. All four report on merge groups (its `ci.yml`, the delivered `guard.yml`
and `claude-review.yml`, and the dco App), so its queue stays on. A required check that doesn't exist yet blocks
every pull request, so the order matters (Migration Plan).

### D4. Dependabot: `github-actions` only

The catalogue is JSON and Markdown, and `scripts/check.py` takes its Python through uv's inline metadata, with no
lockfile Dependabot can update. So claude-plugins gets the `github-actions` ecosystem only: its labels
(`dependencies`, `github_actions`), its generated `tofu/dependabot/claude-plugins.yml` (by
`scripts/dependabot_config.py`, which leaves delivered workflows out, as for troupe and website), the
`dependabot branches` ruleset (keyed on the generated files, so it follows), and `troupe-run/claude-plugins` in
the guard's `DEPENDABOT_REPOSITORIES`, which the guard trusts only where that ruleset exists (a test holds the two
together). `dependabot-issues` reads its repositories from `tofu/labels/dependabot.json`, so it needs no change;
its board step's URL pattern gains the name.

### D5. Auto-merge: a table, the tuple, the token, the switch

`auto_merge.py` refuses to start if a repository in `REPOSITORIES` has no table in `auto-merge.toml`, so both
change together. The merge App's token in `auto-merge.yml` names the repositories, so it gains claude-plugins.
`AUTO_MERGE` is declared `on`, as in the other three (owner to confirm; asked 2026-12-06).

The table's `protected` list adds `scripts/**` (the catalogue validator and its tests: what defines green, as for
infrastructure), `.claude-plugin/**` (the catalogue, which names where each plugin is fetched from), and
`**/hooks/**` and `**/.mcp.json` (a plugin's hooks and MCP servers run commands on every machine that enables it).
A skill's Markdown stays mergeable. Owner to confirm (asked 2026-12-06, with "`scripts/**` only" and "nothing
extra" as the alternatives).

### D6. The dispatcher's environment, not the dispatch App

The dispatcher mints a token for the dispatch App's installation on infrastructure, so the App stays installed on
infrastructure only. claude-plugins gets a main-only `dependabot-dispatch` environment and `DISPATCH_APP_CLIENT_ID`,
declared like website's, and `test_main_only_environments.py` covers the new environment. The owner sets the key
after the apply creates the environment.

### D7. Review credentials stay hand-set

`tofu/review.tf`'s `review_repositories` gains claude-plugins, which sets its `CLAUDE_REVIEW_MODEL`. The two org
secrets aren't OpenTofu's (spec: pr-review), so the owner widens their visibility with the documented commands, now
naming four repositories.

### D8. Delivered files change in every target

`guard.py` (`DEPENDABOT_REPOSITORIES`) and the comments in `claude-review.yml`, `dependabot-dispatch.yml` and
`rerun-capacity.yml` that say where they're delivered change, so troupe and website each get a delivery commit for
each, and claude-plugins gets every file for the first time.

## Risks / Trade-offs

- **A required check nobody can satisfy.** If the review App or its secrets don't reach claude-plugins before the
  apply, `claude review completed` fails on every pull request there. Mitigation: the owner's steps come first.
- **Auto-merge and Dependabot runs fail if their Apps aren't on claude-plugins.** `auto-merge.yml` mints a token
  naming claude-plugins as soon as this merges, and that fails if the merge App isn't installed there, so no pull
  request in any repository is queued until it is. `dependabot-issues` reads claude-plugins's alerts and fails naming
  it. Mitigation: the owner installs both before the merge.
- **The delivery breaks claude-plugins's check.** Mitigation: the delivery preview runs its check before the plan.
- **claude-plugins's `openspec/config.yaml`** says to act on the review's findings "as infrastructure's workflow doc
  says", where development-workflow asks each governed repository's context to state the tiers. A follow-up pull
  request there spells them out; it's tracked by an issue in claude-plugins.

## Migration Plan

1. **Before the merge** (owner, `oob/README.md`): install `troupe-run-merge`, `troupe-run-dependabot` and
   `troupe-run-review` on claude-plugins; widen `REVIEW_APP_PRIVATE_KEY` and `CLAUDE_CODE_OAUTH_TOKEN` to it; confirm
   the infrastructure App and dco are installed on it (#488 left both to confirm). Update the table's dates.
2. **Merge**, then the owner approves the plan of `main`. It shows claude-plugins's ruleset gaining three checks, the
   guard's files, `.github/guard-delivery.json` and `.github/dependabot.yml` created there, its `dependabot
   branches` ruleset, `dependabot-dispatch` environment and policy, `DISPATCH_APP_CLIENT_ID`,
   `CLAUDE_REVIEW_MODEL` and `AUTO_MERGE`, its two Dependabot labels, and one delivery commit in troupe and in
   website for each changed delivered file.
3. **After the apply** (owner): set `DISPATCH_APP_PRIVATE_KEY` in claude-plugins's `dependabot-dispatch`
   environment.
4. **Check**: claude-plugins's next pull request runs `check`, `guard` and the review, and lands through the queue.

Rollback: take claude-plugins out of `guard_targets` and `tofu/required-checks.json` in a pull request; the apply
deletes the delivered files and lifts the required checks.

## Open Questions

- The protected paths and `AUTO_MERGE` value (D5), asked 2026-12-06. Built with the recommendation; a different
  answer changes `auto-merge.toml`, `tofu/auto_merge.tf` and the auto-merge delta only.
