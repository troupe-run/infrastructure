# Tasks

## 1. Owner decisions

- [x] 1.1 Record the owner's answers on DCO, the two-step staging, quality delivery and the licence (design D2, D3,
  D7, D1) in design.md, under "Owner's decisions", with the date. Verify: design.md quotes each answer, and any answer
  that differs from the design's default is reflected in the decisions and tasks below.

## 2. The repository module

- [ ] 2.1 Add `auto_init` (bool, default `false`) and `license_template` (string, default `null`) to
  `tofu/modules/repository/variables.tf`, each described as used only when GitHub creates the repository, and pass
  them to `github_repository.this`. Verify: `tofu validate` passes, and a test in `scripts/tests/` fails if either
  default changes, so adopted repositories never declare a first commit.

## 3. Declaring claude-plugins

- [ ] 3.1 Add `module "repo_claude_plugins"` to `tofu/repositories.tf` (design D1, D4 to D6): description, topics,
  the shared labels plus its (empty) Dependabot labels, `has_projects = true`, `app_bypass_id` the infrastructure App,
  `required_checks = local.checks_for["claude-plugins"]`, `merge_queue = true`, `auto_init = true`,
  `license_template = "apache-2.0"`, and a comment for each choice. Verify: `tofu validate` passes, and
  `uv run scripts/check.py` names whatever else still has to list it.
- [ ] 3.2 Add `"claude-plugins": [{"context": "DCO", "app": "dco"}]` to `tofu/required-checks.json`, and update the
  comment in `repositories.tf` that says where each repository's checks come from. Verify: the required-checks tests
  pass, and a new test fails unless claude-plugins requires exactly `DCO`.
- [ ] 3.3 Add `"claude-plugins": []` to `tofu/labels/dependabot.json`'s repositories. Verify: the labels tests pass.
- [ ] 3.4 Add claude-plugins to `tofu/milestones.json`'s repositories (spec: milestones). Verify: the milestone
  repository check passes.
- [ ] 3.5 Update every other list or test that `check.py` shows must name each managed repository (for example
  `scripts/tests/test_tofu_text.py`). Don't add it to the guard's targets, the review's repositories, auto-merge,
  Dependabot's configuration or `scripts/mutation.json` (design D2, D7). Verify: `uv run scripts/check.py` passes.

## 4. Out-of-band records

- [ ] 4.1 Add claude-plugins to `oob/projects.json` (board linked), `oob/code-security.json` (attached to "troupe-run
  baseline", dependency graph on), `oob/private-vulnerability-reporting.json` (on) and `oob/repository-features.json`
  (pull requests on, Sponsorships off) (design D7). Verify: the oob tests pass.
- [ ] 4.2 Add claude-plugins to the infrastructure App's and dco's rows in `oob/README.md`'s table of the Apps'
  repositories, marked as waiting for the owner's confirmation after the apply. Verify: the table names it under
  exactly those two Apps.

## 5. The contributing guide

- [ ] 5.1 Add `| [claude-plugins](https://github.com/troupe-run/claude-plugins) | Apache-2.0 | DCO |` to
  `org-profile/CONTRIBUTING.md`'s licence table (design D8). Verify: the org-profile sign-off test passes, and fails
  with the row removed.

## 6. Spec tests and docs

- [ ] 6.1 Add tests for the new requirements that this repository can check: claude-plugins is declared with
  discussions off, issues, Actions and projects on, the queue on with the module's default limits, and Apache-2.0 on
  creation. Verify: each test fails when its declaration is changed back.
- [ ] 6.2 Update the README and `docs/development-workflow.md` wherever they list the managed repositories, saying
  claude-plugins isn't governed by the guard yet and pointing to the follow-up issue. Verify: a grep for the other
  repositories' lists finds none that leaves claude-plugins out without saying why.

## 7. The follow-up and the pull request

- [ ] 7.1 File the follow-up issue in troupe-run/infrastructure, on the troupe roadmap board: the bootstrap pull
  request in claude-plugins, then delivering the guard and review and requiring `check`, `guard (workflow rules)` and
  `claude review completed` (design D2). Mark #489 as blocked by it. Verify: `gh issue view <n> --json projectItems`
  shows the board, and #489 lists it as blocked-by.
- [ ] 7.2 Run `uv run scripts/check.py`, and read the pull request's plan once the owner approves `plan-pr`: it
  creates claude-plugins with its settings, labels, ruleset, Actions permissions, alerts, milestones, and the
  contributing guide's update in `.github`, and changes nothing else. Verify: the plan comment's summary, quoted in
  the pull request.

## Workflow follow-up

- After the owner approves the apply: confirm claude-plugins exists with `main`, `LICENSE` reported as Apache-2.0, its
  ruleset and queue. If the apply failed for the App's access (design, Risks), the owner adds it to the App's
  installation and approves another apply, or creates it by hand for an `import` block.
- The owner's hand steps, in order: install dco on claude-plugins;
  `gh project link 1 --owner troupe-run --repo troupe-run/claude-plugins`; confirm the infrastructure App and dco rows
  in `oob/README.md`; then check that the next drift (out of band) run passes.
- Archive the change on the branch before the merge, and comment on #488 after it.
