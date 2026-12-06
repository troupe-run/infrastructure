# Tasks

## 1. Owner decisions

- [x] 1.1 Record the owner's answers on DCO, the two-step staging, quality delivery and the licence (design D2, D3,
  D7, D1) in design.md, under "Owner's decisions", with the date. Verify: design.md quotes each answer, and any answer
  that differs from the design's default is reflected in the decisions and tasks below.

## 2. Adopting the repository

- [x] 2.1 Add `import` blocks to `tofu/imports.tf` for claude-plugins's repository, labels, Actions permissions,
  Dependabot alerts and security updates (design D1). Verify: `tofu validate` passes, and the pull request's plan,
  once the owner has created the repository, shows them as imports, not creations.
- [x] 2.2 Add claude-plugins to the App-token steps in `.github/workflows/tofu.yml` that name the managed repositories
  (the milestone review in `plan (pull request)` and `plan (main)`, and `drift (out of band)`). Verify: the milestone
  review workflow's test passes, and fails with claude-plugins left out.

## 3. Declaring claude-plugins

- [x] 3.1 Add `module "repo_claude_plugins"` to `tofu/repositories.tf` (design D1, D4 to D6): description, topics,
  the shared labels plus its (empty) Dependabot labels, `has_projects = true`, `app_bypass_id` the infrastructure App,
  `required_checks = local.checks_for["claude-plugins"]`, `merge_queue = true`, and a comment for each choice. Verify: `tofu validate` passes, and
  `uv run scripts/check.py` names whatever else still has to list it.
- [x] 3.2 Add `"claude-plugins": [{"context": "DCO", "app": "dco"}]` to `tofu/required-checks.json`, and update the
  comment in `repositories.tf` that says where each repository's checks come from. Verify: the required-checks tests
  pass, and a new test fails unless claude-plugins requires exactly `DCO`.
- [x] 3.3 Add `"claude-plugins": []` to `tofu/labels/dependabot.json`'s repositories. Verify: the labels tests pass.
- [x] 3.4 Add claude-plugins to `tofu/milestones.json`'s repositories (spec: milestones). Verify: the milestone
  repository check passes.
- [x] 3.5 Update every other list or test that `check.py` shows must name each managed repository (for example
  `scripts/tests/test_tofu_text.py`). Don't add it to the guard's targets, the review's repositories, auto-merge,
  Dependabot's configuration or `scripts/mutation.json` (design D2, D7). Verify: `uv run scripts/check.py` passes.

## 4. Out-of-band records

- [x] 4.1 Add claude-plugins to `oob/projects.json` (board linked), `oob/code-security.json` (attached to "troupe-run
  baseline", dependency graph on), `oob/private-vulnerability-reporting.json` (on) and `oob/repository-features.json`
  (pull requests on, Sponsorships off) (design D7). Verify: the oob tests pass.
- [x] 4.2 Add claude-plugins to the infrastructure App's and dco's rows in `oob/README.md`'s table of the Apps'
  repositories, marked as waiting for the owner's confirmation after the apply. Verify: the table names it under
  exactly those two Apps.

## 5. The contributing guide

- [x] 5.1 Add `| [claude-plugins](https://github.com/troupe-run/claude-plugins) | Apache-2.0 | DCO |` to
  `org-profile/CONTRIBUTING.md`'s licence table (design D8). Verify: the org-profile sign-off test passes, and fails
  with the row removed.

## 6. Spec tests and docs

- [x] 6.1 Add tests for the new requirements that this repository can check: claude-plugins is declared with
  discussions off, issues, Actions and projects on, the queue on with the module's default limits, requires exactly
  `DCO`, and is adopted by an `import` block for each resource GitHub already has. Make the oob tests that list every
  managed repository read them from `tofu/repositories.tf` (`scripts/tests/test_oob_managed.py`, moved out of `test_oob.py` for its size limit). Verify: each test fails when its declaration is changed
  back.
- [x] 6.2 Update the README and `docs/development-workflow.md` wherever they list the managed repositories, saying
  claude-plugins isn't governed by the guard yet and pointing to the follow-up issue. Verify: a grep for the other
  repositories' lists finds none that leaves claude-plugins out without saying why.

## 7. The follow-up and the pull request

- [x] 7.1 File the follow-up issue in troupe-run/infrastructure, on the troupe roadmap board: the bootstrap pull
  request in claude-plugins, then delivering the guard and review and requiring `check`, `guard (workflow rules)` and
  `claude review completed` (design D2). Mark #489 as blocked by it. Verify: `gh issue view <n> --json projectItems`
  shows the board, and #489 lists it as blocked-by.
- [x] 7.2 Run `uv run scripts/check.py` on the branch rebased onto main. Verify: it reports "all gates passed"
  (on 743e1db, rebased onto 8fbeb28).

## Workflow follow-up

- Before the plan: the owner runs
  `gh repo create troupe-run/claude-plugins --public --license apache-2.0 --add-readme --description "The troupe-run org's Claude Code plugin marketplace: the agent skills used to work on troupe-run"`,
  adds claude-plugins to the troupe-run-infrastructure and dco Apps' installations, and runs
  `gh project link 1 --owner troupe-run --repo troupe-run/claude-plugins`.
- Once the owner approves `plan-pr`, read the pull request's plan: it imports claude-plugins's repository, labels,
  Actions settings, alerts and security updates, updates its settings and labels, creates its ruleset and milestones
  and the contributing guide's update in `.github`, and changes nothing else. Quote its summary in the pull request.
- After the apply: confirm claude-plugins's ruleset and queue, `LICENSE` reported as Apache-2.0, the infrastructure
  App and dco rows in `oob/README.md` (a standard change if they need a date), and that the next drift (out of band)
  run passes.
- Archive the change on the branch before the merge, and comment on #488 after it.
