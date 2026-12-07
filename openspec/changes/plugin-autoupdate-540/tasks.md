# Tasks

## 1. The policy and the generated settings

- [ ] 1.1 Add `"autoUpdate": true` to the tests' `POLICY` marketplace, and a test that every generated repository's
      `troupe-run` entry has `"autoUpdate": true` (design D2). Keep the omitted case on a policy without the key.
      Verify the real-policy test and the up-to-date test fail before the policy changes
- [ ] 1.2 Set `"autoUpdate": true` on the marketplace in `tofu/claude-plugins.json` and run
      `uv run scripts/claude_settings.py`. Verify `git diff` on `.claude/settings.json` and `tofu/claude-settings/`
      adds only `"autoUpdate": true` to the `troupe-run` entry in each, and
      `uv run pytest scripts/tests/test_claude_settings.py` passes

## 2. Docs

- [ ] 2.1 In `docs/claude-plugins.md`, say that the marketplace updates automatically: after a session starts, an
      installed plugin is updated when a release changes its version, and loads after `/reload-plugins` or at the
      next launch (design D3). Verify the size and prose gates pass in the check

## 3. Verify

- [ ] 3.1 Run `openspec validate plugin-autoupdate-540 --strict` and verify it passes
- [ ] 3.2 Run the delivery preview for each changed target (`uv run scripts/delivery_preview.py run --target <name>`
      for troupe, website and claude-plugins). Verify each passes
- [ ] 3.3 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes
- [ ] 3.4 The plan, run by the owner in this worktree (`uv run scripts/tofu.py plan`, which needs their Touch ID), once
      the orchestrator says it's this change's turn. Verify it shows `.claude/settings.json` changing in troupe,
      website and claude-plugins, one change per target adding only `autoUpdate`, and nothing else

## Workflow follow-up

- Open the draft pull request with `Closes #540`. After plugin-settings-531 merges and applies, rebase onto `main`
  with `--signoff`.
