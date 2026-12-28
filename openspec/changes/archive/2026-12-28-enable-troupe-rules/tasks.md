# Tasks

## 1. The required plugins check

- [x] 1.1 Write the failing tests first in `scripts/tests/test_claude_settings.py` (spec: claude-plugins, "The policy
      names the plugins every governed repository enables"): an entry that leaves a required plugin out fails, naming
      the repository and the plugin; a required name with `@` fails, saying to list the bare name; a `required` that
      isn't a list of unique non-empty names fails; an unknown top-level key (`requried`) fails, naming it; a policy
      with no `required` requires nothing. Verify they fail on the unchanged `claude_settings.py`, for the reason each
      names (done 2026-12-28: the eight refusal tests failed with `DID NOT RAISE PolicyError`; the no-`required`
      test passed, as it describes today's behaviour)
- [x] 1.2 In `scripts/claude_settings.py`, check `required` and the policy's top-level keys in `problems()` (design
      D1, D2), and say so in its docstring. Verify `uv run pytest scripts/tests/test_claude_settings.py` passes, and
      mypy and ruff are clean (done 2026-12-28: 36 passed; `mypy --strict` and `ruff check` clean)

## 2. The policy and the generated settings

- [x] 2.1 Add `"required": ["troupe-rules"]` to `tofu/claude-plugins.json` and append `troupe-rules` to each of the
      four entries (design D3). Bring the test fixture `POLICY` and the tests that name each repository's plugins in
      line with the spec's scenarios, and add a test that reads the real `tofu/claude-plugins.json` and checks every
      governed repository lists `troupe-rules`. Verify that test fails before the policy edit and passes after
      (done 2026-12-28: before, `assert 'troupe-rules' in []`; after, it passes, with only the up-to-date test failing
      until 2.2 regenerates)
- [x] 2.2 Run `uv run scripts/claude_settings.py`. Verify `git diff` shows exactly one added
      `"troupe-rules@troupe-run": true` line (plus a comma on the line before) in each of `.claude/settings.json`,
      `tofu/claude-settings/troupe.json`, `tofu/claude-settings/website.json` and
      `tofu/claude-settings/claude-plugins.json`, with each file's `extraKnownMarketplaces` still the `troupe-run`
      marketplace, and the up-to-date test passes (done 2026-12-28: each of the four files' only `+`/`-` lines are
      the comma and `"troupe-rules@troupe-run": true`; 37 passed)
- [x] 2.3 In `scripts/tests/test_delivery_preview.py`, check that every target's delivered settings enable
      `troupe-rules@troupe-run`. Verify it passes (done 2026-12-28: passes for troupe, website and claude-plugins)
- [x] 2.4 In `docs/claude-plugins.md`, name `troupe-rules` among each repository's plugins, say the policy requires it
      everywhere (`required`) and that the check refuses an entry without it, and give its install command
      (`claude plugin install troupe-rules@troupe-run --scope project`). Verify the size and prose gates pass in the
      check (done 2026-12-28: also the README's "To add a repository" step says an entry lists every `required`
      plugin. The check has no prose gate; its size gate passed, with README.md at 48,361 bytes, under the 49,152
      block)

## 3. Verify

- [x] 3.1 Run `openspec validate enable-troupe-rules --strict`. Verify it passes (done 2026-12-28: valid)
- [x] 3.2 Run the delivery preview for each changed target (`uv run scripts/delivery_preview.py run --target <name>`
      for troupe, website and claude-plugins). Verify each passes, and keep the output for the pull request (done
      2026-12-28 on main f9744a21: `changed` named claude-plugins, troupe and website, each for
      `.claude/settings.json`; each target's `uv run scripts/check.py --delivery passed`)
- [x] 3.3 Run `uv run scripts/check.py`, with its output kept in a scratch file. Verify every gate passes (done 2026-12-28:
      "check: all gates passed", tests in 198.3s)
- [x] 3.4 The plan, run by the owner on this branch (`uv run scripts/tofu.py plan`, which needs their Touch ID).
      Verify it shows `0 to add, 3 to change, 0 to destroy`: one in-place update of `github_repository_file.guard` for
      `.claude/settings.json` in each of troupe, website and claude-plugins, each to the sha256 of its file under
      `tofu/claude-settings/`, and nothing else (owner, 2026-12-28, on 260d8471 over main f9744a21:
      "Plan: 0 to add, 3 to change, 0 to destroy", the three `github_repository_file.guard` updates of
      `.claude/settings.json`: troupe's from 40b4803da7c1 to b6e529c38b37, website's and claude-plugins' from
      f7f8dbc57c2d to cc5d9d5eccce, each the sha256 of its generated copy)

## Workflow follow-up

- Open the draft pull request with `Closes #684`, with the delivery previews' output and the plan as evidence.
- Archive, and put all evidence in the branch, before the owner approves the plan: push nothing after that.
- The owner merges by rebase, through the merge queue, and approves the apply of the delivery.
- After the apply, check that each target's `guard` and CI pass on the App's commit, and that each repository's
  `.claude/settings.json` on `main` enables `troupe-rules@troupe-run`.
- The owner checks the issue's second box in each repository: install the plugin once per clone, start a new session,
  and confirm the four rules are in context (steps in the pull request).
- Comment on #684 with the pull request and the archived change, and check that its card says Done.
