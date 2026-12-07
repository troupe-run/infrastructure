# Tasks

## 1. The org's declarations

- [x] 1.1 Declare claude-plugins' `release` environment, its `main` deployment policy, `RELEASE_APP_CLIENT_ID` and its
  "release branches" ruleset in `tofu/release.tf` (design D1), and add `("repo_claude_plugins", "release")` to
  `MAIN_ONLY` in `scripts/tests/test_main_only_environments.py`. Verify: the test passes, and fails with claude-plugins'
  environment deleted or its policy widened.
- [x] 1.2 Add `release.json` to claude-plugins' label set (`tofu/repositories.tf`, design D5). Verify:
  `scripts/tests/test_labels.py` passes, with a test that the release set goes to troupe and claude-plugins and no
  other repository.
- [x] 1.3 Add both release rulesets to the guard deliveries' `depends_on` (`tofu/guard_delivery.tf`, design D3), with a
  test that every release ruleset in `tofu/release.tf` is named there. Verify: the test passes, and fails with one taken
  out.

## 2. The guard and auto-merge

- [x] 2.1 Add `troupe-run/claude-plugins` to `RELEASE_REPOSITORIES` (`scripts/guard.py`), and make the ruleset-coverage
  tests in `scripts/tests/test_guard_push_and_ci.py` hold for each release ruleset, not just one. Add guard tests for
  the spec's two claude-plugins scenarios (a release pull request passes; a fork's release branch fails). Verify: the
  tests pass, and the coverage test fails with claude-plugins' ruleset removed.
- [x] 2.2 Add a test to `scripts/tests/test_auto_merge_config.py` that `release-please-config.json` and
  `.release-please-manifest.json` are protected in every repository in `RELEASE_REPOSITORIES` (design D4). Verify: it
  passes, and fails with either entry removed from `auto-merge.toml`'s defaults.

## 3. Words and owner steps

- [x] 3.1 Update `README.md` (the `tofu/labels/` and `tofu/release.tf` rows, and the "release branches" paragraph) and
  `docs/development-workflow.md` (`commit-branch-change`'s `RELEASE_REPOSITORIES`, and "The release-branch exemption is
  by name") to say troupe and claude-plugins, and release-credentials' Purpose to name both release workflows.
- [x] 3.2 Write the owner's steps in `oob/README.md`: a "Releasing claude-plugins" section (install before the plan's
  approval, the key after the apply), the App table's row for `troupe-run-release`, the key command and check for
  claude-plugins, and rotation in both environments.

## 4. Verify

- [x] 4.1 `uv run scripts/check.py` passes.
- [x] 4.2 `tofu fmt -check` and `tofu validate` pass.
- [x] 4.3 The pull request's `delivery preview (troupe)`, `delivery preview (website)` and
  `delivery preview (claude-plugins)` jobs pass.
- [x] 4.4 The pull request's plan shows what the design's Migration Plan step 2 lists, and nothing else. Plan of
  f92cbea: 4 to add, 4 to change, 0 to destroy, each one in step 2's list.
- [x] 4.5 Owner (before the plan's approval): `troupe-run-release` installed on claude-plugins, and its date recorded
  in `oob/README.md`'s App table (Migration Plan step 1). Done (owner): added claude-plugins to the installation on
  2026-12-07, relayed by the orchestrator; no token can read the list, so it's recorded as the owner's confirmation.

## Workflow follow-up

- After the merge and the owner's apply: the owner sets `RELEASE_APP_PRIVATE_KEY` in claude-plugins' `release`
  environment (`oob/README.md`, "Releasing claude-plugins"), checked by name.
- After the merge, check #528 closed and its card says Done; comment on #521 with the PR and the archived change. #521 stays open for its second step
  (claude-plugins' release-please config and workflow).
