# Tasks

## 1. Protected and unprotected repositories

- [x] 1.1 Add a reader to `scripts/tofu_text.py` that splits the managed repositories into protected and unprotected
  by `main_ruleset` (design D2). Verify: its tests cover a module with no `main_ruleset`, `app-only`, `none`, and a
  value it doesn't know, which raises `ShapeError`.
- [x] 1.2 Compare `tofu/milestones.json`, the out-of-band records and the App-token steps with the protected
  repositories, using that reader. Verify: with `tofu/repositories.tf` as it is on `main`, every changed test passes
  unchanged in result; and for each list, a test fails when an unprotected repository is named in it and when a
  protected one is missing.

## 2. The warning

- [x] 2.1 Add a `check` block to `tofu/modules/repository/` that fails while `main_ruleset` is `none`, naming the
  repository and the fix (design D3). Verify: `tofu validate` passes for the root and the probe, and a test with
  `scripts/plan_checks.py` turns a failed check inside a module into a warning that names it.

## 3. Declaring workspace

- [x] 3.1 Add `module "repo_workspace"` to `tofu/repositories.tf` (design D4), with a comment for each choice, and
  `"workspace": []` to `tofu/labels/dependabot.json`. Verify: `scripts/tests/test_workspace_repo.py` checks each
  setting and that no `import` block names it, and fails when a setting is changed.
- [x] 3.2 Test that nothing is delivered to workspace (design D5). Verify: the tests fail when workspace is added to
  `guard_targets`, given an ecosystem in `tofu/labels/dependabot.json`, or given a `tofu/dependabot/workspace.yml`.

## 4. Docs

- [x] 4.1 Describe both routes, imported and created by OpenTofu, and the recovery steps (design, Risks) in
  `docs/adding-a-repository.md`, moved out of the README, which was at its size limit. Verify: each step names the file or command it needs, and a search for lists of the
  managed repositories in `README.md` and `docs/` finds none that wrongly leaves workspace out.

## 5. Integration

- [x] 5.1 Run `uv run scripts/check.py` on the branch rebased onto main. Verify: it reports that all gates passed.
- [x] 5.2 Name the expected plan in the pull request's body: workspace's repository, Actions permissions, alerts,
  security updates and labels created, nothing changed or destroyed, and one warning naming workspace. Verify: the body
  lists them.

## Workflow follow-up

- Check the posted plan of the pull request against 5.2 before the merge.
- After the apply: confirm on GitHub that workspace is public and empty with the declared settings, and that the
  infrastructure App can read it.
- Hand over the push of `main`, `main` only, and the dco App's installation (design, Migration Plan).
- Start the second change for #695.
