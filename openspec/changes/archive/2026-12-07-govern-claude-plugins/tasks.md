# Tasks

## 1. Guard delivery and review

- [x] 1.1 Add `module.repo_claude_plugins.name` to `guard_targets` and the module to the delivery's `depends_on`
  (`tofu/guard_delivery.tf`); extend `scripts/tests/test_delivery_targets.py` so claude-plugins gets every guard file
  and its list, and none of the mutation report's files. Verify: the tests pass, and fail with claude-plugins taken
  out of `guard_targets`.
- [x] 1.2 Add claude-plugins to `review_repositories` (`tofu/review.tf`). Verify: the tests that hold the review's
  repositories pass.
- [x] 1.3 Require `check`, `guard (workflow rules)` and `claude review completed` alongside `DCO` for claude-plugins
  (`tofu/required-checks.json`), and update `scripts/tests/test_claude_plugins_repo.py` and
  `scripts/tests/test_required_checks.py`. Verify: the tests pass.

## 2. Auto-merge

- [x] 2.1 Add `[repositories.claude-plugins]` with its protected paths (`auto-merge.toml`), `claude-plugins` in
  `REPOSITORIES` (`scripts/auto_merge.py`), and the merge App token's repositories (`.github/workflows/auto-merge.yml`).
  Verify: the auto-merge config and workflow tests pass, with a test that the protected paths match a catalogue,
  hook and MCP path and not a `SKILL.md`.
- [x] 2.2 Declare `AUTO_MERGE = "on"` for claude-plugins (`tofu/auto_merge.tf`, `depends_on`), and update
  `scripts/tests/test_auto_merge_switches.py`. Verify: the test passes.

## 3. Dependabot and the dispatcher

- [x] 3.1 Give claude-plugins the `github-actions` ecosystem (`tofu/labels/dependabot.json`), generate
  `tofu/dependabot/claude-plugins.yml` with `scripts/dependabot_config.py`, and add the module to `depends_on` in
  `tofu/dependabot.tf`. Verify: the generator's check passes and the generated file has only the `github-actions`
  entry.
- [x] 3.2 Add `troupe-run/claude-plugins` to `DEPENDABOT_REPOSITORIES` (`scripts/guard.py`). Verify: the guard's
  Dependabot tests pass, including the one that holds the set to the rulesets.
- [x] 3.3 Add claude-plugins to the board step's URL pattern in `.github/workflows/dependabot-issues.yml`. Verify:
  its workflow test passes.
- [x] 3.4 Declare claude-plugins's `dependabot-dispatch` environment, main-only policy and `DISPATCH_APP_CLIENT_ID`
  (`tofu/dependabot_dispatch.tf`). Verify: `scripts/tests/test_main_only_environments.py` covers it and passes.

## 4. Words and owner steps

- [x] 4.1 Update the comments in delivered workflows that list where they're delivered (`claude-review.yml`,
  `dependabot-dispatch.yml`, `rerun-capacity.yml`), and the specs' Purposes that list the governed repositories
  (development-workflow, pr-review, auto-merge, dependabot-dispatch-credentials).
- [x] 4.2 Update `README.md` and `docs/development-workflow.md` where they list the guard's targets, the review's,
  auto-merge's and Dependabot's repositories.
- [x] 4.3 Write the owner's steps in `oob/README.md`: the App table rows (merge, Dependabot issues, review), each
  App's install instructions, the review secrets' commands for four repositories, the dispatch key for
  claude-plugins, and the order (before the merge, after the apply).
- [x] 4.4 Raise an issue in troupe-run/claude-plugins (on the board) for its `openspec/config.yaml` to state the
  review's tiers, as development-workflow asks of each governed repository. Raised as troupe-run/claude-plugins#3.

## 5. Verify

- [x] 5.1 `uv run scripts/check.py` passes.
- [x] 5.2 `tofu fmt -check` and `tofu validate` pass.
- [x] 5.3 The pull request's `delivery preview (claude-plugins)`, `delivery preview (troupe)` and
  `delivery preview (website)` jobs pass.
- [x] 5.4 The pull request's plan shows what the design's Migration Plan step 2 lists, and nothing else. Plan of
  6d84666: 21 to add, 10 to change, 0 to destroy, each one in step 2's list.
- [x] 5.5 Owner (before the merge): the Apps installed and secrets widened (Migration Plan step 1), and the App
  table's dates recorded. Done (owner): the merge, Dependabot and review Apps installed and the dco and infrastructure
  Apps confirmed (2026-12-06); both review secrets list exactly the four repositories (2026-12-07).

## Follow-up

- After the merge and the owner's apply: the owner sets `DISPATCH_APP_PRIVATE_KEY` in claude-plugins's
  `dependabot-dispatch` environment (`oob/README.md`, "The dispatch App"), checked by name (was task 5.6, which can
  only run after the apply).
- After the merge, comment on #494 with the PR and the archived change, and check its card says Done.
