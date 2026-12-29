# Proposal

## Why

OpenTofu created `troupe-run/workspace` with no ruleset on `main`, so its first commit could be pushed
(create-workspace-repo, #696). That commit has landed, and every plan now warns that its `main` isn't protected. This is
the second change for #695: it protects `main`, and adds workspace to every list that names the protected
repositories. Some of those lists have no test, so a forgotten one would go unseen.

## What Changes

- workspace's `main` gets the "protect main" ruleset: pull requests only, merged by rebase through a merge queue, with
  every review conversation resolved. The one required check is `DCO`, from the DCO App.
- No App can push to its `main`, and it still receives nothing from here (owner, 2026-12-28).
- workspace joins the milestones, the out-of-band records, the App-token steps, the board's linked repositories, the
  table of Apps and the contributing guide's licence and sign-off table.
- New tests fail when a protected repository is left out of a list that had no test: the board's links, the table of
  Apps, the required checks and the merge queue.
- The contributing guide says workspace takes a plain pull request, with no OpenSpec change and no Claude review.
- workspace's licence, Apache-2.0, is written down as a requirement.

Out of scope: anything delivered to workspace, and Actions, which stays off.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `rulesets`: workspace requires `DCO` alone; it joins the repositories with a queue, its default limits, and resolved
  conversations; a repository that takes pull requests must declare its checks and its queue.
- `repositories`: workspace is licensed Apache-2.0; the roadmap board is linked to every protected repository that has
  projects on.
- `org-profile`: the guide says how a pull request into workspace differs.
- `teams-and-access`: the table of Apps is checked against the repositories that need each one.

## Impact

- `tofu/repositories.tf`, `tofu/required-checks.json`, `tofu/milestones.json`, and `oob/`.
- `.github/workflows/tofu.yml` and `tofu-pr-plan.yml`: the repositories their App tokens name.
- `org-profile/CONTRIBUTING.md`, which the apply writes to `troupe-run/.github`.
- `scripts/tofu_text.py`, the tests, `README.md` and `docs/adding-a-repository.md`.
- The apply creates workspace's ruleset and milestones, turns its auto-merge setting on, and updates one file in
  `.github`. No delivered file changes, so no guard target is affected.
- The owner adds workspace to the DCO App before the merge, and links the board to it.
