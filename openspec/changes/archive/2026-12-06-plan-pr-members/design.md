# Design

## Context

See proposal.md for why. Today `tofu.yml`'s `pr-plan` job runs on `pull_request` in `plan-pr`, an environment any
branch may use, with the owner as its required reviewer. It holds the infrastructure App's key, the state passphrase,
the Cloudflare token and the billing email. The first three are `ephemeral` OpenTofu variables, used only in
`tofu/providers.tf` and the state encryption in `tofu/versions.tf`, and `scripts/plan_secrets.py` fails a plan whose
rendering holds one.

### Threat model

- **Who can push.** The org has one member, the owner (public since 2026-12-06), with no outside collaborators. Every
  agent pushes with the owner's login. So "a member's pull request" includes every agent's pull request, and an agent
  that's wrong or prompt-injected can push anything a person can.
- **What stands in the way.** The guard (git and Claude Code hooks) refuses an agent's push to protected paths, and
  much else. It isn't a security boundary: it runs in the agent's own session, and the openspec config says GitHub
  never tries to tell an agent from the owner (#47). Claude's review and the owner's merge (protected paths are never
  auto-merged) stop a change from *landing*. They don't stop a pushed branch's workflow from *running*.
- **What the approval guarded.** The blind click was the only thing between a push and the secrets. It came before the
  plan, so the owner had only the diff's file list to judge by.
- **Where the danger is.** It's code that runs with the secrets: workflows, the scripts the plan runs, providers
  (including their configuration, which takes ephemeral values), and any OpenTofu code, which can read the process
  environment and print it (D3).

### Probe (troupe-run/infra-probe-prt-env, 2026-12-06)

1. Without an Actions event policy, every `pull_request_target` run failed at startup: "GitHub restricts
   `pull_request_target` on public repositories by default. To allow the event trigger, configure an Actions policy."
   That was true even with no environment.
2. A repository policy (`restrict_action_events`, `allowed_events: [pull_request_target]`, `workflow_path` include
   `.github/workflows/prt*.yml`) let those workflows run. Another workflow's `push` run still started, so a
   path-scoped policy leaves other workflows alone.
3. Under `pull_request_target`, main's copy of the workflow ran, not the branch's edited copy, with
   `GITHUB_REF=refs/heads/main`. It got the secret from a main-only environment with no reviewers.
4. A branch's own workflow naming that environment was refused on `push` (`Branch "feature" is not allowed to deploy`)
   and on `pull_request` (`Branch "refs/pull/1/merge" is not allowed`).
5. `author_association` read `CONTRIBUTOR` for the owner while their membership was private, and `MEMBER` once it was
   public.

## Goals / Non-Goals

**Goals:**
- No approval for a member's pull request that changes only the declaration and its data.
- No new way for a pushed branch to reach a credential without the owner's approval.
- The route, and each reason for it, are shown on the run.

**Non-Goals:**
- Changing the `apply` or `plan-main` environments, or the plan of `main`.
- A read-only App and token for the member route (option C). It would shrink what a leak exposes, but needs a second
  App and Cloudflare token from the owner. It can be added later without changing the routing. A read-only App for
  pull request plans was tried once before: it read merge settings as missing, and showed false changes on every
  repository (README; owner, 2026-10-12). Option C would have to solve that first.
- Stopping a pull request from adding a decoy job named `plan (pull request)` to its own copy of a `pull_request`
  workflow. That's possible today too, and the owner's merge is the gate for it (Risks).

## Decisions

### D1. `pull_request_target`, in a workflow of its own

The plan moves to `.github/workflows/tofu-pr-plan.yml`, triggered by `pull_request_target` (types `opened`,
`synchronize`, `reopened`, `ready_for_review`). The routing therefore comes from `main`, where the pull request can't
edit it, and its environments can be main-only. Its own file is needed because the Actions event policy is an
allowlist: one scoped to `tofu.yml` would block that file's `workflow_run`, `schedule`, `workflow_dispatch` and
`merge_group` triggers.

`merge_group` stays in `tofu.yml`, whose `pr-plan` keeps reporting `plan (pull request)` as skipped on a queue's
commit. The new workflow doesn't take `merge_group`, so the policy allows one event only.

Alternatives: a rule in `tofu.yml` on `pull_request`, or a second unapproved environment open to any branch. Both
were refused because any pushed branch reaches the secrets (Threat model). `workflow_run` after a `pull_request`
run was refused as well: it runs `main`'s workflow too, but it reports its check on a different commit from the pull
request's head, and it needs a hand-made check run to be a required check.

### D2. A routing job with no secrets, and a plan job in the chosen environment

`route` (named `does it need a plan?`, as `changes` is today) has no environment and `contents: read`. It checks out
`main` (the default for `pull_request_target`), fetches `refs/pull/<n>/merge` as git objects only, and runs `main`'s
`scripts/plan_route.py`. It never runs anything from the pull request. The script reads:
- the event's `draft`, `user.login`, `author_association`, `head.repo.full_name`, `head.sha` and the repository;
- the merge commit's changed paths against its first parent (`main`), and which of them it leaves as symlinks.

GitHub remakes the merge ref after each push, asynchronously, so one fetched at once can be the previous head's. The
fetch retries for up to a minute until the merge commit's second parent is the event's `head.sha`, and the script
refuses any other: the route fails and the plan waits for the owner, so a plan of old code is never posted as this
push's (review of #508).

It outputs `plan` (true/false), `environment` (`plan-pr-member` or `plan-pr`), `sha` (the merge commit) and
`reasons`, and writes them to the run's summary. `plan_needed.py`'s rules decide `plan`, as now. A draft or
Dependabot pull request gets `plan=false`, as now.

`plan (pull request)` runs with `environment: ${{ needs.route.outputs.environment || 'plan-pr' }}`, so a failed or
empty route uses the approved one. It checks out exactly `needs.route.outputs.sha`, so the routing and the plan see
the same commit even if GitHub remakes the merge ref in between. Its steps are today's `pr-plan` steps. A pull request
with no merge ref (conflicts) fails in `route` with that message, and the plan then waits for approval in `plan-pr`.
The approval there shows the owner a run that will fail, which is acceptable for a conflicting pull request.

Probe (task 1.2): a `pull_request_target` job with `environment: ${{ needs.route.outputs.env || 'plan-member' }}`
took the fallback, with its secret, when `route` failed, and the routed one when it didn't. `git fetch origin
refs/pull/<n>/merge` gave a merge commit whose first parent is `main`, and `actions/checkout` with `ref:` set to its SHA
checked it out. When `route` fails its `sha` output is empty, so the plan job checks out
`refs/pull/<n>/merge` instead of `main`'s default.

On the member route, the checked-out scripts and `.tf` code equal `main`'s, because the route requires that only data
files under `tofu/` changed (D3). On the owner's route, the pull request's own scripts run, as today.

### D3. The routing rules (`scripts/plan_route.py`)

The member route is taken only when every one of these holds. Any failure gives `plan-pr` with a reason:

1. `head.repo.full_name` equals the repository: a branch here, not a fork. A fork's pull request isn't planned at all
   (`plan=false`, owner 2026-12-06), so rules 2-5 apply only to branches here.
2. `author_association` is `OWNER` or `MEMBER`.
3. Of what OpenTofu reads (every path `plan_needed.py` doesn't list as never read), every changed path is a data file
   under `tofu/`: it ends `.json` or `.yml`, and not `.tf.json` or `.tofu.json`, which are OpenTofu code, or
   `.tfvars.json`, a variable file OpenTofu loads on its own, ahead of the `TF_VAR_` credentials, and no segment of
   it is hidden (`.terraform/` is OpenTofu's own working state). So any
   `.tf` or `.tofu` file, override file, provider lock, `.github/**`, `scripts/**`, `org-profile/**` or delivered
   file takes the owner's route (owner, 2026-12-06: option B).
4. No path is left as a symlink, wherever it is: OpenTofu can read a file through one, and a data file that's a
   symlink to `/proc/self/environ` would be read by `main`'s code.
5. The changed paths could be read. Otherwise the plan goes to `plan-pr` (fail safe). Paths are read NUL-separated
   (`git diff -z`), so git never quotes them: a path with a space, a quote or non-ASCII characters is read like any
   other (review of #508). A path that isn't UTF-8 fails the routing. A path is shown escaped in a reason, so a
   newline in one can't add a line to `$GITHUB_OUTPUT`.

On the member route, then, the code that runs is `main`'s, and only data differs. That rests on one more property,
which a test holds (`test_main_s_tf_code_calls_only_the_listed_file_functions_and_data_sources`): `main`'s `.tf`
code never passes a value from a data file to a file-reading function or a data source. Every call of a file-reading
function is listed with where its path comes from, and every data source is listed, and a new one fails the test
until it's checked and listed. It matches text, so a provider-defined function isn't seen, but adding one changes a
provider, which takes the owner's route. A data file's values can still reach resources'
arguments, and so the plan and its comment, as any data change does today.

**Why not a list of dangerous `.tf` text (the first design, rejected 2026-12-06).** The first version sent a `.tf`
change to the member route unless an added line matched a pattern: `data "external"`, a provider, a non-local module,
`nonsensitive(`, a credential variable's name. Claude's review of #508 found two holes: paths git quotes were never
scanned, and state encryption's `external` key provider, written outside `versions.tf`, runs a command at init. Then a
third, worse one: any OpenTofu code can read the process environment, where the credentials are, with
`file("/proc/self/environ")`, and print it, transformed, in an error message, which lands in the public job log.
Checked with OpenTofu 1.13: `tonumber(base64encode(file(...)))` prints the encoded contents in its error.
Ephemeral variables don't help, since this never touches them. Each hole could be patched, but a list of what's
dangerous in a language as large as HCL can't be shown complete, and the threat model's agent only needs the one
that's missing. Option A (a longer list, with every file-reading function, string escapes and the settings words)
and option C (B now, A kept for later) were offered, and the owner chose B: fewer pull requests skip the approval,
since most change a `.tf` file, but the routine data edits do.

### D4. The member route's lock is read-only

On `plan-pr-member`, `tofu init` runs with `-lockfile=readonly`. A provider that `main`'s lock doesn't name, such as
one that `data "http"` would install by default, fails init before any provider is configured. `scripts/tofu.py`
passes the flag through unchanged. The owner's route keeps today's init.

### D5. Environments

`tofu/environments.tf`'s `ci_environments` gains `"plan-pr-member" = { approval = false, main_only = true }` with the
same secrets as `plan-pr`, which the owner sets from 1Password (README). In step 2 (D7), `plan-pr` becomes
`main_only = true` too, since no pull request plan runs from a branch any more, so a branch can't even ask for an
approval. `scripts/tests/test_main_only_environments.py` covers both.

### D6. The Actions event policy, made once by the owner and checked by `oob.py`

The github provider has no resource for Actions policies (REST `repos/{owner}/{repo}/actions/policies`, API version
2026-03-10). The owner creates it once:

```
gh api -X POST -H "X-GitHub-Api-Version: 2026-03-10" repos/troupe-run/infrastructure/actions/policies --input - <<'EOF'
{"name": "pull request plan", "enforcement": "active",
 "conditions": {"workflow_path": {"include": [".github/workflows/tofu-pr-plan.yml"], "exclude": []}},
 "rules": [{"type": "restrict_action_events", "parameters": {"allowed_events": ["pull_request_target"]}}]}
EOF
```

`oob/actions-policies.json` declares exactly that policy (name, source, enforcement, conditions, rules).
`scripts/oob.py` gets an `actions policies` check. It lists
`repos/troupe-run/infrastructure/actions/policies?has_parents=true`, so a policy added at the org or repository level
shows too. Then it reads each policy by its `_links.self.href`, because the list answers `conditions` and `rules` as
null (seen on the probe's policy). Policies are keyed by name.

**Open question: can the drift job's token read them?** GitHub's permissions table lists the org-level list under
Administration **write** for App installation tokens. The repository rows weren't legible to check. The drift job's
token is read-only (`administration: read`). Owner, 2026-12-06: ship with the read-only token (option c). The check
treats any failed read as an error that names the check and the permission, never as "no policy". If the first CI
drift run after the merge gets a 403, the two options go back to the owner:
- (a) a second token from the same key, scoped to infrastructure with `administration: write`, used for this read
  only;
- (b) checking the policy only in hand runs.

### D7. Two pull requests

A pull request's required check `plan (pull request)` comes from `main`'s `tofu-pr-plan.yml`, which doesn't exist
until the first pull request merges. So:

- **Step 1 (this change's pull request, which closes #507, a sub-issue of #505).** Add `tofu-pr-plan.yml`, `plan_route.py`, `plan-pr-member`,
  the oob check and the docs. `tofu.yml`'s `pr-plan` keeps planning on `pull_request` with approval, so this pull
  request gets its plan as today. After the merge, the apply, and the owner's policy, each later pull request gets two
  runs named `plan (pull request)`: the old one, which waits for approval, and the new one.
- **Step 2 (#506, blocked by #507; its pull request closes #506 and #505).** Remove `changes` and the `pull_request` trigger from
  `tofu.yml`, keeping its `merge_group` report, and make `plan-pr` main-only. Its own plan comes from step 1's workflow.

Between the steps, the owner keeps approving the old run, so nothing is less safe than today. Probe (task 1.1): with
a ruleset requiring a check, a pull request with two same-named runs stayed `BLOCKED` both when one failed and when one
waited for approval, even though the successful run finished last. So a success never hides a failed or waiting run of
the same name, and the window between the steps is safe.

Alternative: one pull request that drops `pr-plan` from `tofu.yml`. Its own required check would never report, and
nothing may bypass it.

## Risks / Trade-offs

- **The member route runs with the secrets, with no one looking first.** → It runs only `main`'s code, on changed
  data (D3). A data file's values reach resources' arguments and the plan, as today, and the plan still passes
  `plan_secrets.py` before it's posted. A future `.tf` change that passes a data value to a file-reading function would
  undo this, and the test in D3 fails until it's checked. Option C (read-only credentials) would shrink this further.
- **Most pull requests still wait for the owner.** → Accepted (owner, 2026-12-06): any `.tf` change does. A later
  change could widen the member route only with a reason it's safe, which the first design couldn't give.
- **`pull_request_target` runs with a token that can write.** → Its permissions are `contents: read` and
  `pull-requests: write` (to comment), as today. The cache is read-only under this trigger, and `setup-uv` caching is
  turned off to be sure.
- **`pull_request_target` would give a fork's pull request the secrets once approved.** → A fork's pull request isn't
  planned at all, as today: `route` gives `plan=false` with a summary saying forks aren't planned (owner, 2026-12-06).
  If outside contributors arrive, allowing an approved plan for them is a one-line change in `plan_route.py`, which
  would send them to `plan-pr`.
- **The owner's membership could be made private again.** → `author_association` would read `CONTRIBUTOR`, and every
  plan would wait for approval: it fails safe and is visible in the summary.
- **A pull request can add a decoy `plan (pull request)` job to a `pull_request` workflow of its own.** → That's true
  today. The owner merges, and protected `.github/**` is never auto-merged. Not changed here.
- **The Actions policy is deleted or widened by hand.** → Plans fail to start (deleted), or the drift job fails
  (either).
- **A data file that OpenTofu reads on its own.** → OpenTofu reads `*.tf.json` and `*.tofu.json` as configuration and
  loads `*.tfvars.json` and `*.tfvars` as variable values, so rule 3 excludes each; the tests name each kind, and the
  property tests generate them.

## Migration Plan

1. Step 1 merges. The owner approves its `plan (main)` apply, which creates `plan-pr-member`, and sets its secrets
   from 1Password, as README's environment loop does for the others.
2. The owner creates the Actions policy (D6), and runs `uv run scripts/oob.py` to see it match.
3. The first member pull request after that shows the new run's plan without an approval, and the old run waiting.
   That's the step 2 pull request itself.
4. Step 2 merges and is applied. `plan-pr` becomes main-only, and `tofu.yml` stops planning pull requests.

Rollback: delete the policy (new plans fail to start) and revert step 2. `tofu.yml`'s `pr-plan` then plans with
approval again. `plan-pr-member` can stay; with no workflow naming it, it's unused.
