# Design

## Context

See proposal.md for why. What shapes the approach:

- `scripts/tofu_text.py` reads which repositories are protected from `main_ruleset`. The milestones, three `oob/`
  records and the App-token steps are already held to it (create-workspace-repo design D2).
- The contributing guide's table is held to `tofu/required-checks.json`, not to the protected repositories. A
  repository missing from that file is missed by both.
- workspace has Actions off, so nothing that runs as a workflow can report there. DCO is an App.
- GitHub refuses a ruleset that requires an App's check until that App is installed on the repository ("Invalid
  integration ids": merge-queue design, Probe results).

## Goals / Non-Goals

**Goals:**
- A protected repository left out of any list that must name it fails `scripts/check.py`, naming the repository and the
  file.

**Non-Goals:**
- Checking which repositories an App is really installed on. No token here can read that
  (`oob/README.md`), so a test can hold only the written table.

## Decisions

### D1. DCO is the only required check

`tofu/required-checks.json` gains `"workspace": [DCO]`, and its module takes `local.checks_for["workspace"]`, as the
others do. claude-plugins's other three checks are workflows, which workspace doesn't have.

### D2. The queue is on, once a probe shows DCO reports without Actions

The DCO App subscribes to `merge_group` itself, and it reports on the queues of troupe, infrastructure and
claude-plugins. All three have Actions on, so that doesn't show what happens with Actions off. The public throwaway
`troupe-run/infra-probe-dco-no-actions` has Actions off and gets the ruleset planned here:

1. A signed-off pull request passes DCO, queues, gets DCO on the merge group, and lands.
2. A pull request with no sign-off fails DCO, and GitHub refuses to queue it.

If DCO hadn't reported on the merge group, the choice between no queue and Actions on would have gone to the owner.

**Results (2026-12-29).** Actions was off throughout, and the repository had no workflow run:

- Before the DCO App was installed on it, GitHub refused the ruleset with a 422, "Invalid integration ids". After, it
  accepted it.
- The signed-off pull request passed `DCO` and was queued. The `dco` App posted `DCO`, success, on
  `gh-readonly-queue/main/pr-1-…`, and that commit (`d4ea1df`) became `main`'s head.
- The one with no sign-off got `DCO` "action required" and was blocked. A merge through the REST API still landed it,
  because the login is an org owner's and the ruleset lets owners bypass on pull requests, as the spec says.
- With the bypass taken out of the ruleset, the same merge of a second unsigned pull request was refused with a 405,
  naming `DCO`. `gh pr merge` only turned on auto-merge: it stayed out of the queue, and `main` didn't move.

The limits are the module's defaults (5 builds, 60 minutes), as website's and claude-plugins's. The lower ones on
troupe and infrastructure exist for macOS runners, and workspace uses no runner.

- **Alternative: prove it on workspace's first pull request.** Rejected: that's after the apply, on a live repository.

### D3. Each untested list is derived from the declaration

One new test file, `scripts/tests/test_protected_lists.py`, with one check for each list. Each returns the problems it
finds, so a test can give it a repository that's missing and one that shouldn't be there. The expected names come from
`tofu/repositories.tf`, never from a second list:

| List | Must name |
|---|---|
| `oob/projects.json`, the board | exactly the protected repositories with `has_projects = true` (`.github` has it off) |
| `oob/README.md`, `troupe-run-infrastructure`'s row | exactly the protected repositories |
| `oob/README.md`, `dco`'s row | at least each repository that requires `DCO`. The App is also on `.github`, which doesn't |
| `tofu/required-checks.json` | exactly the repositories that take pull requests, each used by its own module |
| `merge_queue = true` | every repository that takes pull requests |

The fourth closes the gap for the contributing guide too, since its table is held to that file.

`scripts/tofu_text.py` gains one reader for a module's settings, and `main_rulesets` uses it, so the text is read one
way.

- **Alternative: rows for the other Apps.** Rejected: those Apps belong to what workspace doesn't receive, and their
  rows aren't lists of the protected repositories.

### D4. The licence is a requirement, and the guide's row is tested

The licence file is in workspace, which `scripts/check.py` can't read offline. The requirement is checked against
GitHub once, in this change. `test_workspace_repo.py` holds the guide's row to Apache-2.0 and DCO.

### D5. The guide's workflow has a case for workspace

The guide applies to every repository, and its workflow asks for an OpenSpec change and Claude's review. workspace has
neither, so "How work flows" says so in one sentence (coordinator, 2026-12-29, from the owner's choice to deliver
nothing). Without it, a contributor would wait for a review that never comes.

## Risks / Trade-offs

- **[The DCO App isn't on workspace when the apply runs]** → GitHub refuses the ruleset and the apply fails part way.
  The owner adds the App before the merge, and a task here waits for it.
- **[The board isn't linked when the drift job runs]** → The job reports it until the owner runs the link command.
- **[A pull request opened in workspace before the App was added has no DCO check]** → Close and reopen it. There are
  none today.

## Migration Plan

1. The owner adds workspace and the probe to the DCO App. The probe runs, and is deleted.
2. The owner links the board: `gh project link 1 --owner troupe-run --repo troupe-run/workspace`.
3. This pull request merges, and the owner approves the plan of `main`.

Rollback: set `main_ruleset = "none"` again and take workspace out of the lists the tests name. The owner's immediate
way out is editing the ruleset on GitHub.
