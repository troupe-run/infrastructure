# Tasks

## 1. The policy and the generator

- [x] 1.1 Write a failing test first that this repository's current `.claude/settings.json` round-trips through the
      renderer (`json.loads` then `json.dumps(indent=2)` plus a newline) byte for byte (design D2). Verify it passes on
      the unchanged file, so the generator moves no hook line
- [x] 1.2 Add `tofu/claude-plugins.json` (design D1) and `scripts/claude_settings.py` with `generated()`, `stale()`,
      `write()` and the policy checks: a plugin name holding `@`, a guard target with no entry, an entry that is
      neither a target nor `infrastructure`, and an `autoUpdate` that isn't a Boolean (design D1, D3). Tests for each
      refusal, named for what they check, and for troupe's, website's and this repository's generated settings
      (spec: claude-plugins scenarios). Verify `uv run pytest scripts/tests/test_claude_settings.py` passes
- [x] 1.3 Run `uv run scripts/claude_settings.py`. Verify `git diff .claude/settings.json` adds only
      `extraKnownMarketplaces` and `enabledPlugins` after `$schema`, `tofu/claude-settings/` holds exactly
      `troupe.json`, `website.json` and `claude-plugins.json`, and the up-to-date test passes

## 2. The delivery

- [x] 2.1 In `tofu/guard_delivery.tf`, deliver `tofu/claude-settings/<repository>.json` as each target's
      `.claude/settings.json` (design D4). Verify `tofu fmt -check` and `tofu validate` pass
- [x] 2.2 Link `tofu/claude-settings` into `delivery_preview.py`'s scratch module (design D4), with a test that the
      evaluated delivery gives troupe its own copy (enabling `troupe-decisions`) and website its own (not enabling
      it). Verify `uv run scripts/delivery_preview.py deliveries` shows each target's settings matching its generated
      file, and `changed` names troupe, website and claude-plugins
- [x] 2.3 Add `tofu/claude-settings/` to `guard_tests_needed.DEPENDS_ON` and a scope for `tofu/claude-plugins.json`
      and `tofu/claude-settings/**` to `scripts/check-paths.toml` (design D5), with their tests updated. Verify the
      tests of both pass

- [x] 2.4 Send `tofu/claude-settings/**` and `tofu/claude-plugins.json` to the owner's plan route (design D7; owner,
      2026-12-08, on the review's decision thread), with a `claude-plugins` requirement (`ci-apply`'s spec is at its
      size limit) and tests. Verify the new tests fail on `main`'s `plan_route.py` and pass on this one, and that
      other `tofu/` data still takes the member route (on `main`'s: 4 failed, 2 passed; on this one: 6 passed, and
      `test_plan_route.py` 83 passed)

## 3. Docs

- [x] 3.1 Say in a new `docs/claude-plugins.md`, linked from the `.claude/settings.json` bullet in
      `docs/development-workflow.md` ("Where the guard comes from"; that file is at its size ceiling, so the link
      replaced a section and the paragraph after it was tightened) and the README's delivery section, that
      `.claude/settings.json` is generated per repository from `tofu/claude-plugins.json`, and how to regenerate it;
      and, for contributors, that each enabled plugin is installed once per clone with
      `claude plugin install <plugin>@troupe-run --scope project`. Verify the size and prose gates pass in the check

## 4. Verify

- [x] 4.1 Run `openspec validate plugin-settings-531 --strict` and verify it passes (valid)
- [x] 4.2 Run the delivery preview for each changed target (`delivery_preview.py run --target <name>` for troupe,
      website and claude-plugins). Verify each passes, and keep the output for the pull request (each target's
      `uv run scripts/check.py --delivery passed`; troupe's tests 99.2s)
- [x] 4.3 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (first
      run: `docs/development-workflow.md` over its size ceiling, so the section moved to `docs/claude-plugins.md`;
      second: `test_delivery_targets` and `test_plan_route` needed the per-target copy, updated; then every gate
      passed in 1d06e8cc's commit hook, tests in 142.3s)
- [x] 4.4 The plan, run by the owner in this worktree (`uv run scripts/tofu.py plan`, which needs their Touch ID).
      Verify it shows `.claude/settings.json` changing in troupe, website and claude-plugins, one change per target,
      and nothing else (owner, 2026-12-08, on 2c3c7db9 over main e4fd0861:
      "Plan: 0 to add, 3 to change, 0 to destroy", the three `github_repository_file.guard` updates of
      `.claude/settings.json`: troupe's to a62aad37db63, website's and claude-plugins's to e9fed19ee000, each the
      sha256 of its generated copy, from 60ccf965fe7e, the shared file. An earlier run on a branch behind main showed
      0/6/0, reverting #530's claude-review.yml, and wasn't used: the branch was rebased onto main, then onto #529's
      applied state)

## Workflow follow-up

- Open the draft pull request with `Closes #531`, and say that #518 stays open: it lists the workspace `CLAUDE.md`, the
  private `coordination-tooling` skill, local overrides, retiring the personal skills and the launch prompt as still
  to do, and says whether enabling now is safe before #521.
- Archive, and put all evidence in the branch, before the owner approves the plan: push nothing after that.
- The owner merges by rebase, through the merge queue, and approves the apply.
- Check #531 is closed and its card says Done, and #518 is still open; comment on #531 with the pull request and the
  archived change.
