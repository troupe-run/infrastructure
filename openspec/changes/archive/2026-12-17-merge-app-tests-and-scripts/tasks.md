# Tasks

## 1. Fixtures from the sweep

- [x] 1.1 Record troupe#735 (test-only, 1,442 lines), troupe#771 (2,347 source lines) and troupe#796 (complexity 16)
  with `uv run scripts/auto_merge.py judge troupe <n> --every --tape <file>` on the owner's read-only login, trimmed as
  the earlier fixtures are, and record each in `provenance.json`. Verify: each file loads in a `Replay`, and
  `provenance.json` says how it was made.

## 2. Test lines (#586; design D1, D2)

- [x] 2.1 Add `[defaults] tests` to `auto-merge.toml` and its strict reader; verify with config tests: the committed
  patterns class the spec's example paths as tests or not; a missing `tests`, a wrong type, or `tests` in a
  repository's table fails naming the key.
- [x] 2.2 `size` counts only source lines against `max_lines`, reports test lines, keeps test files in `max_files`,
  and treats a rename as a test only when both names are; verify with tests named for what they check: troupe#735
  holds on size; troupe#771 fails with `2347 > 800`; troupe#796 still fails on complexity; 40 test files fail the file
  limit; a source file renamed into `tests/` counts as source. The two refusing fixtures also fail on main's code.

## 3. The unprotected list (#587; design D3, D4)

- [x] 3.1 `Rules` keeps default and own entries apart and gains `unprotected`; `parse_config` reads it from a
  repository's table and refuses it without `protected`, with a wrong type, or as a literal path a default entry
  protects; verify with config tests naming `repositories.<name>.unprotected` in each error.
- [x] 3.2 `is_protected` lifts only own entries, the delivered list still protects, and the Dependabot path's
  exemptions keep their meaning; verify with tests: an infrastructure change to only `scripts/mutation_locator_check.py`
  or `scripts/tests/test_auto_merge.py` passes `protected`; `scripts/auto_merge_git.py`, `scripts/mutation_report.py`,
  `scripts/plan_checks.py` and a new `scripts/new_helper.py` don't; a pattern reaching `scripts/guard.py` doesn't lift
  it; a delivered path doesn't lift; the existing Dependabot exemption tests pass unchanged.
- [x] 3.3 infrastructure's `unprotected` in `auto-merge.toml` (D4), with its comment, and `.agents/skills/**` added to
  its `protected` (delivered, so protected: the rule approved for #587); verify with a test on the
  committed config naming each of the six entries unprotected and `scripts/**`' other files protected.

## 4. Keeping the list honest (design D5)

- [x] 4.1 Write `docs/protected-scripts.md`: every file directly in `scripts/` and `tests/`, protected or not, with
  the reason (delivered, write token, secrets, imported, decides green, workflow security), and link it from
  `docs/pull-requests.md`'s Auto-merge section; verify by 4.2's doc test passing.
- [x] 4.2 `scripts/tests/test_auto_merge_protected_scripts.py`: delivered, workflow, import, lifts-something and doc
  checks; verify each check fails when its fact is broken (a test per check feeding it a broken tree or text), and
  passes on the committed tree.

## 5. Spec split, docs and the whole check

- [x] 5.1 Move "Nothing protected changes" and the claude-plugins and release requirements to `auto-merge-protected`
  (design D6) and point their citations there; verify: the moved requirements are byte-identical to their
  `auto-merge` text, and `grep -rn "Nothing protected changes" scripts auto-merge.toml docs` names the new capability.
- [x] 5.2 Update `docs/pull-requests.md` (the limits: test lines; the protected list: infrastructure's scripts) and
  `auto-merge.toml`'s infrastructure comment; verify with `grep -n "every script" docs auto-merge.toml README.md`
  showing no stale line.
- [x] 5.3 Run `uv run scripts/check.py` in full in the commit hook (slot through the coordinator), size gates included;
  verify it passes and `openspec validate merge-app-tests-and-scripts --strict` passes. Done: the full check passed in edf59c5d's hook
  (158s), after its first attempt failed the size gate on `scripts/auto_merge.py` (51,592 bytes), fixed by moving the
  config reader to `scripts/auto_merge_config.py` (design D7); strict validation passes.
- [x] 5.4 The plan: the PR body names the expected plan, "no changes" (only `scripts/`, `auto-merge.toml`, docs and
  the OpenSpec change); verify against CI's posted plan, or the owner's local plan if the coordinator arranges one. Done: the owner's local plan
  (`uv run scripts/tofu.py plan`) on edf59c5d, 2026-12-17 14:53: "No changes. Your infrastructure matches the
  configuration."

## Workflow follow-up

- After Claude's review of the last push is clean: archive into the last implementation commit, lease-push, run
  `openspec validate auto-merge --type spec --strict` and `openspec validate auto-merge-protected --type spec
  --strict`, check the synced `auto-merge` spec is under 49,152 bytes, mark ready, and send ready-to-queue to the
  coordinator.
- After the merge: check #586 and #587 closed and their cards Done; close #427 with a comment listing its sub-issues
  and their PRs, and set its card to Done.
