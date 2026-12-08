# Tasks

## 1. The policy and the generated settings

- [x] 1.1 Add `"autoUpdate": true` to the tests' `POLICY` marketplace, and a test that every generated repository's
      `troupe-run` entry has `"autoUpdate": true` (design D2). Keep the omitted case on a policy without the key.
      Verify the real-policy test fails before the policy changes (it did: `marketplace` differed by `autoUpdate`;
      26 others passed)
- [x] 1.2 Set `"autoUpdate": true` on the marketplace in `tofu/claude-plugins.json`. Verify the up-to-date test fails
      until `uv run scripts/claude_settings.py` runs (it did), that `git diff` on `.claude/settings.json` and
      `tofu/claude-settings/` then adds only `"autoUpdate": true` to the `troupe-run` entry in each (four files, one
      key each), and that `uv run pytest scripts/tests/test_claude_settings.py` passes (27 passed)

## 2. Docs

- [x] 2.1 In `docs/claude-plugins.md`, say that the marketplace updates automatically: after a session starts, an
      installed plugin is updated when a release changes its version, and loads after `/reload-plugins` or at the
      next launch (design D3). Verify the size gate and the docs tests pass in the check (they did, in 3.3's run)

## 3. Verify

- [x] 3.1 Run `openspec validate plugin-autoupdate-540 --strict` and verify it passes (valid)
- [x] 3.2 Run the delivery preview for each changed target (`uv run scripts/delivery_preview.py run --target <name>`
      for troupe, website and claude-plugins). Verify each passes (`changed` named exactly those three, each with only
      `.claude/settings.json`; each target's `uv run scripts/check.py --delivery passed`)
- [x] 3.3 Run `uv run scripts/check.py` with its output kept in a scratch file, and verify every gate passes (all
      gates passed; tests 4831 passed, 25 skipped in 170.1s; again after the rebase onto main fc5a300c: 4837 passed,
      25 skipped in 134.4s; and onto main b8e96522: 4887 passed, 25 skipped in 142.8s)
- [ ] 3.4 The plan, run by the owner in this worktree (`uv run scripts/tofu.py plan`, which needs their Touch ID), once
      the orchestrator says it's this change's turn. Verify it shows `.claude/settings.json` changing in troupe,
      website and claude-plugins, one change per target adding only `autoUpdate`, and nothing else

## Workflow follow-up

- Open the draft pull request with `Closes #540`. After plugin-settings-531 merges and applies, rebase onto `main`
  with `--signoff`.
