# Tasks

## 1. The differential baseline

- [ ] 1.1 Build the differential corpus (every string literal in `scripts/tests/*.py` that reads as a command, a path,
  or a commit or pull request text, plus each `check-paths.toml` scope) and record `origin/main`'s guard.py
  decisions over it (`shell_decisions` for Bash and PowerShell, `grantable`, `grantable_push`, `edit_decision` on
  four branches, `commit_message`, `pr_title`, `pr_description`, `check_scope`), with the network seams faked
  alike; record the corpus size, decision count and main's SHA here.

## 2. The split

- [ ] 2.1 Generate the ten modules and the new guard.py (design D1, D2), each opening with the source note and a
  docstring; ruff and mypy `--strict` pass, and `wc -c` shows every `scripts/guard*.py` under 49,152 bytes
  (record the sizes).
- [ ] 2.2 Show the split only moved code: every line of `origin/main`'s guard.py occurs in the new files at least
  as often as before, apart from the lines listed (imports, docstring, re-exports, and 2.3-2.5's edits); record the
  check's output.
- [ ] 2.3 `GUARD_MODULES` in `guard_facts.py`, `OPENSPEC_ALL_PATHS` built from it, and `guard_is_reviewed` hashing
  guard.py and every module (design D3, D4). Tests: an edited module, a module missing on `origin/main`, and a
  module missing on disk each mean no grant; a module change selects every spec for strict validation. They fail
  before the change and pass after.
- [ ] 2.4 The gh "not listed" fix and the commit-checks timeout message name the module each list now lives in;
  their tests updated to the new text.
- [ ] 2.5 `conftest.py` copies every module into its throwaway repository; the eight `monkeypatch.setattr(guard,
  ...)` calls patch the module that reads the name (design D2); no other test changes.
- [ ] 2.6 Remove `scripts/guard.py` from `[size.allow]` in `quality-gates.toml`; the size gate passes.
- [ ] 2.7 Update the docs that say a list or setting lives in `scripts/guard.py` (`docs/`, `README.md`) to name its
  module; the docs gates pass.

## 3. Delivery

- [ ] 3.1 Add the ten modules to `guard_files` in `tofu/guard_delivery.tf` and to `DEPENDS_ON` in
  `scripts/guard_tests_needed.py`; a test checks that the modules guard.py imports equal `GUARD_MODULES`, are all
  delivered and are all in `DEPENDS_ON`, and fails with a module left out of any of them (spec: guard-delivery).
  `tofu fmt` and `tofu validate` pass.
- [ ] 3.2 Fresh-clone check: for troupe, website and claude-plugins, clone `main` into a temp directory, put this
  branch's delivered guard files in place, and run each entry point (`pre-commit`, `commit-msg`, `pre-push`,
  `claude-pre-tool-use` with a Bash payload, `claude-session-start`, `check-scope`, `ci --help`); record each
  repository's SHA and that every entry ran (exit code and first line).
- [ ] 3.3 The pull request body names the expected plan: for each of troupe, website and claude-plugins, ten
  `scripts/guard_*.py` created, `scripts/guard.py` and `.github/guard-delivery.json` changed; 30 to add, 6 to
  change, 0 to destroy.

## 4. Proof of no behaviour change

- [ ] 4.1 Re-run 1.1's corpus through the split guard; the decisions are byte-identical to main's apart from 2.4's
  two fixes (list each differing line's rule). Record the counts here.
- [ ] 4.2 `uv run scripts/check.py` passes on the full check (with the slot); record the test count.

## Workflow follow-up

- Check the PR's CI plan against 3.3 once it posts.
- After the merge, check #350 closed and its card says Done; comment on it with the PR and the archived change.
