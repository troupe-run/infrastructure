# Design

## Context

See proposal.md for why. What shapes the approach:

- Three App-token steps, one in `tofu-pr-plan.yml` and two in `tofu.yml`, name every managed repository. GitHub answers
  422 when one doesn't exist, so a pull request that declares a new repository and names it there fails its own plan
  (claude-plugins-repo design D1).
- Tests hold those steps, `tofu/milestones.json` and the `oob/` records equal to the repositories in
  `tofu/repositories.tf`.
- `github_repository_milestone` takes the repository's name as a string, so nothing orders it after the repository.
- The "protect main" ruleset refuses a direct push, the owner's included. The workspace's first commit is an ordinary
  push of `main`.
- The infrastructure App manages these repositories' settings already. GitHub's docs say "If the app creates any
  repositories, the app will automatically be granted access to those repositories as well"
  ([installing a GitHub App](https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party)).

## Goals / Non-Goals

**Goals:**
- One documented way for OpenTofu to create a repository, which the next one can follow.
- No list can name a repository too early, and none can go on leaving it out once it's protected.

**Non-Goals:**
- Anything in proposal.md's "Out of scope".
- Creating and protecting a repository in one change (D1).

## Decisions

### D1. Two changes, split at the first push

This change creates the repository with `main_ruleset = "none"`. The first commit is then pushed. The second change
turns the ruleset on and adds the repository to every list. The push has to fall between them: it needs the
repository to exist, and has to come before a ruleset that refuses direct pushes.

- **Alternative: one change, with token steps that skip a repository that doesn't exist.** Rejected: the ruleset would
  be created in the same apply, before the first push, and the owner accepted two changes (2026-12-28).
- **Alternative: `auto_init`, so GitHub makes a first commit.** Rejected: pushing the workspace's own history would
  then be refused as not a fast-forward.

### D2. "Unprotected" is read from the declaration, not kept in a list

A managed repository whose module sets `main_ruleset = "none"` is unprotected. The module's variable already
describes `none` as "a repository not protected yet". `scripts/tofu_text.py` gains one reader that splits the managed
repositories into protected and unprotected, and the milestone, out-of-band and token-step tests compare their lists
with the protected ones. They fail in both directions: an unprotected repository in a list, and a protected one
missing from it.

Removing that one line in the second change therefore makes every list that still leaves workspace out fail.

- **Alternative: a file naming the repositories being created.** Rejected: a second place to keep in step, which could
  be left behind.

`tofu/labels/dependabot.json` still names every managed repository. The module reads its labels from there, and
nothing in it needs the repository to exist.

### D3. Every plan warns until it's protected

The module gains a `check` block that fails when `main_ruleset` is `none`, naming the repository and the fix.
`scripts/plan_checks.py` already turns a failed check into an annotation and a line in the posted plan. It's a
warning, so it doesn't stop the plan that creates the repository. The daily plan of `main` repeats it.

### D4. workspace's settings

Public, issues and projects on (owner, 2026-12-28), discussions and wiki off, rebase only. Actions off, because
nothing is delivered and it has no workflow: one added by hand would never run. `has_projects` is on from the start,
so the board can be linked when the second change records it. No `app_bypass_id`: only repositories that receive the
guard name the App (spec: rulesets). The merge queue stays off until there's a ruleset, which the module's
precondition requires.

### D5. Nothing is delivered, and a test says so

A new test file, `scripts/tests/test_workspace_repo.py`, checks that workspace isn't a guard target, that no evaluated
delivery names it, that it has no Dependabot ecosystem and that no `tofu/dependabot/workspace.yml` exists. It fails
with a message saying why: the owner chose a repository that receives nothing (2026-12-28).

The collision between a tracked `.github/` and the clone of `troupe-run/.github` is settled in the workspace itself,
which clones it into `dot-github/` (owner, 2026-12-28). So this test protects a decision, not a workaround.

## Risks / Trade-offs

- **[GitHub documents that an App gets access to a repository it creates, but that's untested here]** → If a step after
  the creation gets a 403 or 404, the apply fails part way and still commits its state. The owner adds workspace to the
  App's installation and re-runs the plan. If OpenTofu then plans to replace the repository, `prevent_destroy` refuses:
  the owner deletes the empty repository on GitHub, and the next plan creates it again. Nothing is lost, because this
  is before the first push.
- **[`main` is unprotected between the two changes]** → The repository holds nothing but the skeleton, and every plan
  warns (D3).
- **[What OpenTofu can't manage isn't checked on workspace until the second change]** → The org's code security
  configuration is the default for new public repositories, so GitHub attaches it on creation. The second change
  records it, and the drift check then reads it.

## Migration Plan

1. This pull request merges, the owner approves the plan of `main`, and the apply creates the repository.
2. The owner, or the orchestrator, runs `git push origin main` from the workspace, `main` only. Never `--all` or
   `--mirror`: Orca's checkpoint refs hold an earlier commit with the private plan file.
3. The owner adds workspace to the dco App's installation, and confirms the infrastructure App has it.
4. The second change (#695) protects it.

Rollback before the push: a pull request replaces the module with a `removed` block that doesn't destroy it (README,
"Changing the org"), and the owner deletes the empty repository.
