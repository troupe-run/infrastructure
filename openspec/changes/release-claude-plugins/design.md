# Design

## Context

troupe releases with release-please, which runs as the `troupe-run-release` App (spec: release-credentials). The org's
part of that is in `tofu/release.tf` (a `release` environment limited to `main`, `RELEASE_APP_CLIENT_ID`, and the
"release branches" ruleset that reserves `release-please--*` to the App), `tofu/labels/release.json` (the two labels
release-please finds its pull request by), `RELEASE_REPOSITORIES` in `scripts/guard.py` (the guard's exemption for a
release branch, trusted only where the ruleset reserves the name), and the owner's steps in `oob/README.md`. See
proposal.md for why claude-plugins now needs the same.

claude-plugins was brought under governance by #494 (govern-claude-plugins): it receives the guard, requires `check`,
`guard (workflow rules)`, `claude review completed` and `DCO`, and is judged by auto-merge.

## Goals / Non-Goals

**Goals:**
- claude-plugins gets exactly what troupe has from the org for release-please, and each difference is stated here.
- The guard's exemption never arrives in a repository before the ruleset that makes the branch name trustworthy.

**Non-Goals:**
- claude-plugins' `release-please-config.json`, manifest and release workflow. They're #521's second step, in that
  repository, after this is applied.
- Changing how troupe releases. troupe's resources keep their addresses and values.

## Decisions

### D1. Separate resources for claude-plugins, not a `for_each` over troupe's

claude-plugins gets its own `github_repository_environment.release_claude_plugins`, its main-only policy,
`github_actions_variable.release_app_client_id_claude_plugins` and `github_repository_ruleset.release_branches_claude_plugins`
in `tofu/release.tf`, with the same values as troupe's.

- **Why:** troupe's resources keep their addresses, so the plan shows only additions for claude-plugins and no
  `moved` blocks. It's the shape `tofu/dependabot_dispatch.tf` already uses for one App's environment in several
  repositories. The tests that hold these declarations (`test_main_only_environments.py`, and the guard's
  `release_ruleset_repositories`) read `repository = module.<name>.name` from each block, which a `for_each` over a
  map would not give them.
- **Alternative:** one `for_each` over `{troupe, claude-plugins}` with `moved` blocks for troupe's four resources.
  One declaration instead of two, but it moves live state for no change in behaviour and needs both tests rewritten
  to read a map. Worth it when a third repository releases; not for a second.

### D2. The same App, the same key, the same 1Password item

claude-plugins' release workflow mints `troupe-run-release`'s token, as troupe's does. The owner adds claude-plugins
to the App's installation ("Only select repositories") and sets `RELEASE_APP_PRIVATE_KEY` in claude-plugins' `release`
environment from the same `troupe-run-release` item.

- **Why:** release-please needs the same permissions in both (contents, pull requests and issues write, metadata
  read), and the owner decided it's released "the way troupe is". A second App would be a second key to keep and
  rotate, with no narrower permission to show for it: an installation token is minted for one repository's run, and
  each environment holds its key for `main` only.
- **Difference from troupe:** none in the App. `oob/app-installations.json` declares only each App's permissions and
  repository selection, both unchanged, so it isn't edited; the repository list it can't hold is `oob/README.md`'s
  App table, which gains claude-plugins with the owner's confirmation date (spec: teams-and-access). Rotating the key
  now means setting it in both environments, which the README's rotation steps say.

### D3. The guard's deliveries wait for the release rulesets

`github_repository_file.guard` in `tofu/guard_delivery.tf` gains `github_repository_ruleset.release_branches` and
`github_repository_ruleset.release_branches_claude_plugins` in its `depends_on`.

- **Why:** the delivered `scripts/guard.py` with claude-plugins in `RELEASE_REPOSITORIES` exempts any
  `release-please--*` branch there. Until the ruleset exists, anyone with write access could push one and skip the
  branch rule. The Dependabot exemption is ordered the same way (dependabot-exemption design D7). Within one apply,
  the ruleset is created first, then the guard is delivered.
- **Difference from troupe:** the delivery's `depends_on` didn't name troupe's ruleset, which already existed. Naming
  both makes the order part of the declaration for any later release repository too; it changes nothing in the plan.

### D4. Auto-merge: the protection is already there; a test holds it

`auto-merge.toml`'s `[defaults] protected` lists `release-please-config.json` and `.release-please-manifest.json`, and
defaults apply to every repository, claude-plugins included. So `auto-merge.toml` doesn't change. A test in
`scripts/tests/test_auto_merge_config.py` asserts both are protected in every repository in the guard's
`RELEASE_REPOSITORIES`, so a release repository added later without the protection fails the check.

- A plugin's `plugin.json` stays unprotected (govern-claude-plugins D5). release-please writes the version there and
  in `.claude-plugin/marketplace.json` (already protected), in its own pull request, which auto-merge never queues
  because its commits are a bot's. A person who bumps a version by hand would have to change the marketplace entry
  too, since claude-plugins' catalogue check refuses the two disagreeing, and that change is protected.

### D5. Labels: claude-plugins' set takes `release.json`

`module.repo_claude_plugins`'s `labels` gains `jsondecode(file("${path.module}/labels/release.json"))`, as troupe's
has. No other repository gets them.

### D6. DCO is the release config's job, not the org's

claude-plugins' `main` requires `DCO`, as troupe's does. troupe's release pull request passes it because its
`release-please-config.json` sets `signoff` to the release App's bot account. That belongs to claude-plugins' own
config (#521's second step), so it's named there, not built here.

## Risks / Trade-offs

- [The plan's ruleset names an App not yet installed on claude-plugins] → The owner installs the App before approving
  the plan (Migration Plan step 1), as troupe's was installed before its ruleset. Until the key is set, nothing in
  claude-plugins mints the token, so nothing fails.
- [`scripts/guard.py` changes in three delivered copies] → The delivery previews for troupe, website and
  claude-plugins run on the pull request; the change only adds a name to a set the three already read.
- [Two copies of the release declarations drift apart] → The main-only test and the ruleset-coverage test read both,
  and the coverage test now checks every repository in `RELEASE_REPOSITORIES` has a ruleset of its own.

## Migration Plan

1. **Owner, before approving the plan:** add claude-plugins to `troupe-run-release`'s installation and record the date
   in `oob/README.md`'s App table (`oob/README.md`, "Releasing claude-plugins").
2. **The plan of `main`** shows, for claude-plugins: the `release` environment, its `main` deployment policy,
   `RELEASE_APP_CLIENT_ID`, the "release branches" ruleset, and the two `autorelease:` labels in its label set; and
   `scripts/guard.py` updated in troupe, website and claude-plugins (`guard_targets`). Nothing else.
3. **Owner, after the apply:** set `RELEASE_APP_PRIVATE_KEY` in claude-plugins' `release` environment with the
   documented command, and check it by name.
4. **#521's second step**, in troupe-run/claude-plugins: release-please's config, manifest and workflow.

Rollback: revert the pull request. The plan removes claude-plugins' environment, variable, ruleset and labels, and
delivers the previous `scripts/guard.py`, after which no claude-plugins branch is exempt.
