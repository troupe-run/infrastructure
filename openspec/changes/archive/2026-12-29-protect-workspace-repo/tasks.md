# Tasks

## 1. The probe

- [x] 1.1 Run design D2's two pull requests on `troupe-run/infra-probe-dco-no-actions`, and record the results in the
  design. Verify: `gh api` shows the `DCO` check from the `dco` App on the merge group's commit, that commit is `main`'s
  head, and the unsigned pull request is refused.
- [x] 1.2 Delete the probe. Verify: `gh repo view` says it doesn't exist.

## 2. The lists with no test

- [x] 2.1 Add the reader of a module's settings to `scripts/tofu_text.py` and use it in `main_rulesets`. Verify: the
  existing `tofu_text` tests pass unchanged, and new ones cover a quoted, an unquoted and a missing setting.
- [x] 2.2 Add `scripts/tests/test_protected_lists.py` with design D3's checks. Verify: each passes on `main`'s
  declarations before workspace is protected, and for each a test shows the problem named when a repository is missing,
  and when one is there that shouldn't be.

## 3. Protecting workspace

- [x] 3.1 Remove `main_ruleset = "none"` from `repo_workspace`, and declare its required check and merge queue. Verify:
  before the lists change, the tests fail naming workspace for every list in 3.2; `test_workspace_repo.py` checks the
  ruleset, `DCO` alone, the queue and that no App may push.
- [x] 3.2 Add workspace to `tofu/required-checks.json`, `tofu/milestones.json`, the four `oob/` records, the three
  App-token steps, the table of Apps and the contributing guide's table. Verify: the tests in 3.1 pass, and each
  `oob/` value was read from GitHub.
- [x] 3.3 Bring `README.md` and `docs/adding-a-repository.md` in line: the queue's repositories, and that an App whose
  check is required is installed before the merge. Verify: a search of both, and of the specs, finds no list of the
  protected repositories that wrongly leaves workspace out.
- [x] 3.4 Verify the licence: GitHub's licence API reports `Apache-2.0` for workspace, and a test holds the guide's row.
- [x] 3.5 Add workspace's case to the guide's "How work flows" (design D5). Verify: `test_workspace_repo.py` fails
  without it.

## 4. Integration

- [x] 4.1 Confirm with the owner that workspace is on the DCO App, and date the table's row. Verify: the owner's answer,
  through the orchestrator.
- [x] 4.2 Run `uv run scripts/check.py` on the branch rebased onto `main`. Verify: it reports that all gates passed.
- [x] 4.3 Name the expected plan in the pull request's body. Verify: the body lists workspace's ruleset and milestones
  created, its auto-merge setting and `.github`'s contributing guide updated, nothing destroyed, and no `main_protected`
  warning.

## Workflow follow-up

- Check the posted plan against 4.3 before the merge.
- The owner links the board (design, Migration Plan).
- After the apply: read workspace's rules from GitHub, and check that the drift job reports nothing about workspace.
