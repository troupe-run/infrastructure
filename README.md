# troupe-run/infrastructure

How the troupe-run GitHub organisation builds software. This repo is not the product: troupe itself lives in
[troupe-run/troupe](https://github.com/troupe-run/troupe). It owns two things (Decision troupe-run/troupe#25):

- **The org as code.** OpenTofu declares the org's settings, its repositories and their labels, and the files of
  [troupe-run/.github](https://github.com/troupe-run/.github), which is a target only. What OpenTofu can't manage is
  checked for drift from [`oob/`](oob/README.md).
- **The development process.** The `development-workflow` spec and its guard, which governs this repo and is
  delivered to troupe, the website and [claude-plugins](https://github.com/troupe-run/claude-plugins), the org's
  Claude Code plugin marketplace. The rules are in [docs/development-workflow.md](docs/development-workflow.md).

Work follows OpenSpec: an issue, then a change under `openspec/changes/`, on a branch named after it, then a pull request
that closes the issue. Specs live in `openspec/specs/`.

## Layout

| Path | What it holds |
|---|---|
| `tofu/` | The OpenTofu root module and its encrypted, committed state |
| `tofu/modules/repository/` | One managed repository: settings, labels, security features (Dependabot alerts and security updates, secret scanning and push protection), and protection against deletion |
| `tofu/labels/` | Label sets as data. `troupe.json` is troupe's `cap:*` capability labels: a new capability gets its label by a pull request here. `release.json` is release-please's two labels on troupe and claude-plugins. `dependabot.json` is the labels Dependabot applies, and which ecosystems each repository has, so Dependabot uses them rather than creating its own |
| `tofu/dependabot.json`, `tofu/dependabot/`, `tofu/dependabot.tf` | Each repository's Dependabot configuration. `dependabot.json` is the policy every repository shares: the weekly schedule, the cooldown before an update, the `chore(deps)` commit prefix, each ecosystem's directory, and the dependencies a repository's ecosystem ignores (troupe's `uv` ignores its own workspace members). Which ecosystems a repository has, and their labels, come from `tofu/labels/dependabot.json`. `scripts/dependabot_config.py` generates `tofu/dependabot/<repository>.yml` from them (run it after changing either; a test fails while a file is stale), and `dependabot.tf` delivers each to its repository's `.github/dependabot.yml`, this one's included |
| `tofu/probe/` | Points the same module at a throwaway repo, to show drift behaviour without touching a live one |
| `tofu/guard_delivery.tf` | The guard's files in each repository that receives it, and the generated list of them |
| `tofu/environments.tf` | CI's four environments on infrastructure (`plan-pr`, `plan-pr-member`, `plan-main`, `apply`), and the website's `github-pages`, which only `main` may deploy through |
| `tofu/release.tf` | What the release workflows of troupe and claude-plugins need: in each, the `release` environment, limited to `main`, the release App's client ID, and the ruleset that lets only the App create or update `release-please--*` branches. The App and its key are set up by hand ([oob/README.md](oob/README.md#the-release-app-set-up-by-hand)) |
| `tofu/board.tf` | What the org's automated runs need to write to the troupe roadmap board, to put an issue they opened on it (website's weekly link check, and the schedule watch and `dependabot-issues` here) or to set its `Capability` options' descriptions after an approved apply: a `board` environment on website and on infrastructure, each limited to `main`, and the board App's client ID in each. The App and its key are set up by hand ([oob/README.md](oob/README.md#the-board-app-set-up-by-hand)) |
| `tofu/docs.tf` | What troupe's release workflow and infrastructure's milestones notice need to start the website's build: a `docs` environment on troupe and on infrastructure, each limited to `main`, and the docs App's client ID in both. The App and its key are set up by hand ([oob/README.md](oob/README.md#the-docs-app-set-up-by-hand)) |
| `tofu/dependabot_issues.tf`, `tofu/dependabot_dispatch.tf` | What the Dependabot issues workflow needs. `dependabot_issues.tf` holds the `dependabot-issues` environment on infrastructure, limited to `main`, and the `troupe-run-dependabot` App's client ID. `dependabot_dispatch.tf` holds a `dependabot-dispatch` environment on troupe, website and claude-plugins, each limited to `main`, and the `troupe-run-dispatch` App's client ID in both. Their dispatcher uses it to start the workflow when Dependabot acts there. The Apps and their keys are set up by hand ([oob/README.md](oob/README.md#the-dispatch-app-set-up-by-hand)) |
| `tofu/milestones.json`, `tofu/milestones.tf` | The release milestones (0.1.0 to 0.20.0, and 1.0.0; each a planned troupe release described by what a user gets), the same in every managed repository so the roadmap board groups them by title. A finished release is closed by setting its state, never removed, and a milestone's key never changes, so a rename happens in place. A key and a title can differ: the title is the version, so anything that reads the file uses the title. GitHub refuses two milestones with one title, so titles that move between milestones take two applies: each first gets an `interim_title`, such as `0.2.0 (renumbering)`, applied instead of its title, and a later change removes it. Between that change's merge and its apply, the interim titles are on GitHub but no longer declared, so the drift job is red until the apply; say so before the owner approves |
| `tofu/dns.json`, `tofu/dns.tf` | troupe.run's DNS records in Cloudflare: the site's, the org's and Pages' domain verification, the mail lockdown and the CAA policy, and the zone's Universal SSL setting, declared off so Cloudflare adds no CAA records of its own. No record is proxied, TTLs are automatic, and a record's key never changes, so an edit happens in place. The zone, the token and the nameservers at Gandi are set up by hand ([oob/README.md](oob/README.md#trouperuns-dns-set-up-by-hand)) |
| `org-profile/` | The source of `troupe-run/.github`'s files, byte for byte |
| `scripts/guard.py` and its `scripts/guard_*.py` modules, `scripts/guard_pytest.py`, `.githooks/`, `.claude/settings.json`, `.github/workflows/guard.yml` | The guard: this repo's own, and the source of every delivered copy |
| `.agents/skills/`, `.claude/skills/` | OpenSpec's skills, as `openspec update` writes them at the version `guard.yml` pins. The files under `.agents/skills/` are delivered with the guard's, so every governed repository has the same skills; the `.claude/skills/` links are symlinks, which each repository keeps itself, and the guard's `skill-links` checks them. See "Moving the OpenSpec version" in [docs/tool-versions.md](docs/tool-versions.md#moving-the-openspec-version) |
| `docs/development-workflow.md` | Every rule the guard enforces, and how an override works |
| `docs/commit-checks.md` | What a commit runs before it's made, and what a pull request's CI scopes its check by |
| `docs/guard-commands.md` | Which `git` and `gh` commands the guard's Claude rules reach, and how it reads their flags |
| `docs/pull-requests.md` | From pull request to merge: working on a pull request, linking issues, the merge gates and auto-merge |
| `docs/delivery-preview.md` | The delivery preview: what it runs in each target before a delivery, what to do when it fails, and how a target's tests check a delivered script without copying its wording |
| `docs/tool-versions.md` | Tool versions: the OpenSpec pin and its skills, the guard's Node, and the supported Python |
| `docs/scheduled-workflows.md` | Scheduled workflows: how late GitHub starts them, and the events that pace auto-merge and the capacity sweep |
| `docs/mutation-testing.md` | Mutation testing: the nightly run, the report on each ready pull request, and what each judges by |
| `oob/` | What OpenTofu can't manage, and `scripts/oob.py`'s declarations |
| `.github/workflows/schedules.yml`, `scripts/watch_schedules.py`, `scripts/watched-schedules.json` | The schedule watch: daily, it checks each scheduled workflow listed in `watched-schedules.json` (scheduled workflows in website, troupe and this repository) is still on and has run on its schedule, and keeps one "Scheduled workflows stopped running" issue on the board while one isn't (spec: schedule-watch, #60). A new scheduled workflow is watched by adding it to the list |
| `.github/workflows/openspec-pin.yml`, `scripts/openspec_pin.py` | The OpenSpec pin check (spec: dependency-updates, #577): Dependabot doesn't read `OPENSPEC_VERSION` in `guard.yml`, so every Monday this compares it with npm's latest `@fission-ai/openspec` and keeps one "OpenSpec pin is behind" issue on the board while it's behind. It never moves the pin; see "Moving the OpenSpec version" in [docs/tool-versions.md](docs/tool-versions.md#moving-the-openspec-version) |
| `.github/workflows/milestones-notice.yml` | The milestones notice: on a push to `main` that changes `tofu/milestones.json`, it dispatches the website's deploy with the docs App's token, so troupe.run's `/status/` shows the new release list (spec: milestones, #124). `/status/` reads the file on `main`, not GitHub's milestones, so it shows the change once the dispatched deploy finishes, even while the apply still waits |
| `.github/workflows/claude-review.yml` | Claude's review: on each member's pull request, opened or updated, drafts included, and on each reply to one of its open must-fixes, Claude posts its findings as comments. It's advisory, except that its last job, `claude review completed`, is a required check that the review of the head completed and its sessions read every changed source and test file (#242, #279: a large pull request's reading is split across sessions, with follow-ups for what one leaves; prose left unread is a warning, and data is left to its tests), and its run can read the code and comment, nothing else: its comments come from `troupe-run-review[bot]`, an App that can't write code. It reads the org's contributing guide from a checkout of `.github`, and its log names each tool call Claude was refused, but nothing else of the session. Delivered to each of the guard's targets with its files. The App and the Claude token are set up by hand ([oob/README.md](oob/README.md#the-review-app-and-the-claude-token-set-up-by-hand); spec: pr-review, #154) |
| `.github/workflows/dependabot-issues.yml`, `scripts/dependabot_issues.py` (with `dependabot_github.py` and `dependabot_tracking.py`), `.github/workflows/dependabot-dispatch.yml` | Gives each Dependabot pull request in troupe, website, claude-plugins and this repository its issue, and adds `Closes #<n>` to its description. Dependabot's own runs start it: here directly, and in troupe, website and claude-plugins through `dependabot-dispatch.yml`, delivered with the guard's files. A daily backstop does the same work. Any run that finds a pull request an event should already have handled reports it in the "Dependabot events missed" issue. See "Dependabot pull requests" in [docs/development-workflow.md](docs/development-workflow.md#dependabot-pull-requests) |
| `.github/workflows/mutation.yml`, `scripts/mutation_issues.py` | Nightly mutation testing (spec: mutation-testing, #325): every night at 03:23 UTC, each repository `scripts/mutation.json` lists (today troupe) is mutated at its `main`, and each module under 60% or below its baseline in its repository's `quality-gates.toml` gets one `test-quality` issue on the board, filed by the `troupe-run-test-quality` App. It never blocks a merge. See [docs/mutation-testing.md](docs/mutation-testing.md) |
| `.github/workflows/mutation-pr.yml`, `scripts/mutation_pr.py`, `scripts/mutation_run.py`, `scripts/mutation_report.py`, `scripts/mutation_settings.py`, `scripts/mutation_children.py`, `scripts/mutation.json` | The pull request report: once, when a pull request is ready, the changed functions or lines are mutated, and one comment lists the survivors on changed lines with the head it measured and the runtime; a later push marks it as not current, and the `mutate` label mutates again. It's a report, not a gate. Delivered with the guard's files, only to the repositories `mutation.json` lists. `mutation.json` holds every setting both runs judge by, and its `repositories` is the one list of repositories that get coverage and mutation testing (#332) |
| `.github/workflows/auto-merge.yml`, `.github/workflows/hold-label.yml`, `scripts/auto_merge.py`, `scripts/auto_merge_github.py`, `auto-merge.toml`, `tofu/auto_merge.tf` | Auto-merge (spec: auto-merge, auto-merge-dependabot, auto-merge-protected, merge-credentials; #319, #320): on `main` only, whenever a pull request's checks finish or its `hold` label changes in troupe, infrastructure, website or claude-plugins (a label change reaches it as the run of `hold-label.yml`, delivered with the guard's files, which has no permissions or secrets: GitHub blocks `pull_request_target` on public repositories without an Actions event policy, #595), and on a best-effort 15-minute schedule, it judges each open pull request against the safe-PR rule and, as that repository's `AUTO_MERGE` variable says, queues it as the `troupe-run-merge` App (`on`, as it is in each: the first three since #320, claude-plugins since #494), comments that it would have (`dry-run`), or does nothing (`off`). It never runs a pull request's code. `auto-merge.toml` holds the protected list and the limits; [docs/protected-scripts.md](docs/protected-scripts.md) gives the reason each of this repository's scripts is protected or not. `tofu/auto_merge.tf` declares the main-only `auto-merge` environment that holds the App's key, and each repository's switch. The App is set up by hand ([oob/README.md](oob/README.md#the-merge-app-set-up-by-hand)). See "Auto-merge" in [docs/pull-requests.md](docs/pull-requests.md#auto-merge) |
| `tofu/test_quality.tf` | What the nightly mutation run needs to file its issues: the `mutation-issues` environment on infrastructure, limited to `main`, and the `troupe-run-test-quality` App's client ID. The App and its key are set up by hand ([oob/README.md](oob/README.md#the-test-quality-app-set-up-by-hand)) |
| `scripts/` | `tofu.py` (the only way to run `tofu`), `oob.py` (drift checks), `plan_checks.py` (a plan's failed check blocks as warnings on the run), `milestone_review.py` (the open issues with no milestone, on a plan that closes a milestone), `plan_secrets.py` (fails a plan job if any rendering of the plan holds a key), `check.py` (the repo's check), `python_pin.py` (every place a script runs names the supported Python; spec: python-pin), `check-paths.toml` (what a change to each path needs from the check), `guard.py` |

## Setup

You need:
- [uv](https://docs.astral.sh/uv/), which fetches the Python the scripts and hooks run on (the lower bound of
  `requires-python` in `pyproject.toml`; [tool-versions.md](docs/tool-versions.md#supported-python), "Supported
  Python") when it's missing;
- OpenTofu 1.8 or later (`brew install opentofu`);
- optionally, TFLint at the version `.tflint.hcl` names (`go install github.com/terraform-linters/tflint@<version>`; the
  check's skip notice prints the exact command).
  CI always runs it; without it, a local check says the `tflint` gate is skipped and runs the rest;
- the 1Password CLI (`op`), signed in to the account named in `scripts/tofu.py`;
- `gh`, logged in with read access to the org.

```
uv sync
uv run scripts/check.py          # ruff, mypy --strict, pytest, tofu fmt and validate, tflint; needs no secret
```

The first run of the check turns the git hooks on (`core.hooksPath = .githooks`), and says so. From then on, each
commit runs the check first and needs a Conventional Commit message on a branch named after an OpenSpec change. A
Claude Code session turns the hooks on too, and its hooks refuse the same shortcuts.

## Writing tests and workflows here

- **Tests run inside `git commit`**, under the guard's pre-commit hook, so they inherit `GIT_AUTHOR_NAME` and
  `GIT_AUTHOR_EMAIL`, which beat `git -c user.email=...`. A test that makes commits as a given author uses
  `git commit --author="Name <email>"`. Check by running it with both variables set (#167).
- **CI runs the tests with `GITHUB_ACTIONS=true`.** A test of code that reads it, `CI` or another runner variable sets
  or unsets it in each case (`monkeypatch.setenv` or `delenv`). Run such tests both ways before pushing.
- **Real-shell tests** (`scripts/tests/test_guard_nested.py`) run only where the shell exists: pwsh isn't on the
  owner's Mac, so its rows run only on CI. A row that needs a program only some runners have (zsh, `/usr/bin/time`,
  `timeout`, cmd) is limited to those runners. macOS has no `timeout`, so `timeout 900 <cmd>` fails at once there.
- **After rebasing a workflow change**, check every new step's `if:` and `steps.<id>` against the step ids that still
  exist. A condition naming a removed step merges cleanly, reads as `''`, and skips the step silently (#177). Give a
  new step a test that it shares its gating step's condition, as `scripts/tests/test_board_job.py` does.
- **Gate a workflow on `author_association` only where a wrong answer fails safe.** It reads `MEMBER` only while
  that membership is public; a private member shows as `CONTRIBUTOR`, like any outsider who once had a pull request
  merged. `tofu-pr-plan.yml`'s route uses it that way: if the owner's membership turns private, every plan waits for
  the owner. Otherwise ask `repos/<repo>/collaborators/<login>/permission`, as `claude-review.yml`'s gate does (#208).
- **To see what a guard change does in troupe before it's delivered,** clone troupe fresh into a scratch directory
  (never a shared checkout) and run the branch's guard over it:
  `GITHUB_REPOSITORY=troupe-run/troupe CLAUDE_PROJECT_DIR=$PWD uv run --no-project --python 3.15 <worktree>/scripts/guard.py ci --base <sha> --head HEAD --branch main`
  (add `--title` for a pull request). The clone has no hooks turned on, so commit there normally; don't set
  `core.hooksPath`. Delete it after, and never push from it. For a target's own checks, use the delivery preview's
  replay ([docs/delivery-preview.md](docs/delivery-preview.md)).

## Running a plan

```
uv run scripts/tofu.py init
uv run scripts/tofu.py plan
uv run scripts/oob.py            # drift in what OpenTofu can't manage (CI runs it too, with --ci)
```

`scripts/tofu.py` runs `tofu` in `tofu/` as the `troupe-run-infrastructure` GitHub App:
- **When the secrets are already in the environment** (`TF_VAR_github_app_pem`, `TF_VAR_state_passphrase`,
  `TF_VAR_billing_email` and `TF_VAR_cloudflare_api_token`), as they are in CI, it uses them.
- **Otherwise** it runs `tofu` under `op run`, which takes the secrets from the 1Password references in
  `tofu/secrets.env` for that one run. Expect a 1Password prompt.
- **Without either,** it stops before contacting GitHub or Cloudflare and names what's missing.

No secret is ever written to the repo. The state is encrypted, and is unreadable without the passphrase. The App's
key is ephemeral input, so a saved plan doesn't hold it either: applying a saved plan asks for the key again.

A local plan is read-only and always safe to run. Changes reach the org through CI (below).

Before a local plan, `git fetch` and check `git log HEAD..origin/main`. CI commits the state after each apply in a
commit of its own, so a branch cut before it plans against the previous state and shows changes that are already
applied. If only state commits are ahead, `git merge --ff-only origin/main`.

`op run` asks for Touch ID in each new shell and gives up after about a minute. If the owner is away, say so and try
again when they're back, rather than looping. After two timeouts, or when the owner is on remote control (the approval
doesn't reach a remote session), ask them to run the command in their own terminal.

CI also plans `main` every day at 06:17 UTC, so drift (a change made on GitHub rather than declared here) shows within
a day. A plan with changes waits for your approval like any plan of `main`; one with none asks nothing. Beside each
plan of `main`, the `drift (out of band)` job runs `scripts/oob.py --ci`, and fails on any difference in what OpenTofu
can't manage ([oob/README.md](oob/README.md)). It reads with a token that can only read, except infrastructure's
Actions policies, which only Administration write may read: those alone go with a second token that holds just that,
on infrastructure alone. GitHub pauses a public repository's scheduled workflows after 60 days without activity in it.
`gh workflow enable tofu.yml` turns the daily plan and that check back on.

GitHub starts scheduled runs late here, often by hours (the 06:17 plan has started around 11:30 to 16:45). Before
saying no scheduled run fell in a window, list the runs
(`gh run list -R troupe-run/infrastructure --workflow tofu.yml --branch main --json createdAt,databaseId`). To correct
an issue comment, post a new one: editing a comment through `gh api` is refused.

Two reds after a merge aren't drift. A changed `cap:*` description makes the drift job report the board's
`Capability` option until the apply's `board descriptions (main)` job sets it; a pull request's plan never shows board
options (only `plan (main)` reads them). And in the run that sets them, the drift job doesn't wait for that job, so it
can fail before the descriptions are set: compare the two jobs' times (`gh run view <id> --json jobs`).

A daily or manual plan of `main` waits for CI on `main` first (`scripts/main_ci.py`): on the newest commit CI runs on,
so the App's state commits are looked past. While CI is running it waits, up to 25 minutes. If CI failed, or didn't
finish in time, the run fails before planning, and its summary names the commit and links the CI run. A red `main`
fails every daily run until it's green, and no input lets a run skip the wait. The `drift (out of band)` job still
runs, whatever CI's result. To recover:
- **Broken code:** merge a fix pull request. Its own run plans and applies once CI passes.
- **A flaky failure:** re-run the failed CI jobs (`gh run rerun <id> --failed`). When they pass, the merge's own run
  starts.
- **Something urgent:** a break-glass apply from your machine (below).
- **Several merges close together:** re-run CI only on `main`'s head, which holds the earlier merges. CI on `main` has
  one cancel-in-progress group, so re-running an older commit cancels the head's run, and the other way round.

A merge that lands during that wait makes CI cancel its run on the older commit. Then the run is superseded, not red:
`main` on GitHub has moved past the commit it checked, so it plans nothing, asks for nothing and doesn't fail. Its
summary names the commit it checked and the newer merge, whose own run plans `main` once CI passes on it. A cancel
with `main` unmoved, or moved only by state commits, still fails as red CI does.

A merge is applied by its own run, the one that starts when CI passes on it. Every plan of `main` reads `main`'s
current state, not the state of the commit that started the run (`scripts/plan_target.py`). So when another run gets
there first, such as a daily run while CI is still going, the merge's own run plans the state that apply left. It
shows no changes and asks for nothing. When state has been committed after a later merge, the earlier merge's run
plans nothing, and the later one's run plans both. Each run's summary names the commit it planned and why.

The schedule watch (`schedules.yml`, daily at 12:11 UTC) notices when that happens to a watched workflow in another
repository, such as website's weekly link check: it opens an issue here, on the board, that names the workflow and the
command that turns it back on. It can't notice this repository going quiet, since it's paused with it. GitHub doesn't
say what counts as activity; commits are assumed to, so merges and the state commits after each apply should keep this
repository active. For a sub-daily net (auto-merge's, and each repository's capacity sweep), it also reports a schedule
that started fewer than its `min_runs_per_day` in the last 24 hours
([docs/scheduled-workflows.md](docs/scheduled-workflows.md)). Run `uv run scripts/watch_schedules.py` to see what it
would report; outside CI it changes nothing.

## Changing the org

Changes are planned and applied by two workflows (spec `ci-apply`): `tofu (pull request)`
(`.github/workflows/tofu-pr-plan.yml`) plans pull requests, and `tofu` (`.github/workflows/tofu.yml`) plans and applies
`main`. Your part is the apply's approval, and a pull request's plan approval only where it still needs one:

1. **Open a pull request.** Once it's ready, `does it need a plan?` routes it, running `main`'s copy of the workflow
   (`pull_request_target`), so the pull request can't change the routing. Its `plan (pull request)` job then:
   - **plans with no approval** (`plan-pr-member`) when you or an agent opened it from a branch here, and of what
     OpenTofu reads it changes only data files under `tofu/` (`*.json`, `*.yml`: labels, milestones, required checks,
     DNS records, descriptions, Dependabot configuration), with no symlink;
   - **waits for your approval** (`plan-pr`) when its author isn't an org member, or it changes anything else
     OpenTofu reads: any `.tf` file, `.github/`, `scripts/`, the provider lock, OpenTofu JSON, `org-profile/`, or the
     delivered Claude settings' sources (`tofu/claude-settings/`, `tofu/claude-plugins.json`). The
     run's summary lists each reason. Read the diff, then approve: on the run, **Review deployments**, tick `plan-pr`,
     **Approve and deploy**. A routing job that fails also lands here;
   - **isn't planned** for a fork's pull request (owner, 2026-12-06).

   GitHub notifies you of each waiting run. The plan appears as one comment on the pull request, updated on each push.
   Put `scripts/oob.py`'s output in the pull request yourself.

   The plan is a required check: the pull request can't merge until the plan has succeeded, after your approval where
   it waits for one. A pull request that changes only files OpenTofu never reads (`openspec/`, `docs/`, `oob/`,
   `scripts/tests/`, `README.md`, `CLAUDE.md`, and the Python tooling's `pyproject.toml` and `uv.lock`; the list is
   in `scripts/plan_needed.py`) skips the plan, which counts as passed and asks you for nothing. So does a
   Dependabot pull request, whose run gets no secrets to plan with ("Dependabot pull requests" in
   `docs/development-workflow.md`). Anything else is planned, including a file the list doesn't know about and the
   provider lockfile, `tofu/.terraform.lock.hcl`.
2. **Merge.** Once CI and `guard` pass on `main`, the `plan (main)` job plans unattended and shows the plan in the
   run's summary, with any delivered file's mode to set below it ("Delivering the guard"). A plan with neither ends
   there.
3. **Read that plan, then approve the `apply` job** (`apply` environment). It applies exactly the saved plan you
   read, sets the modes it listed, then commits the new encrypted state to `main` as the App:
   `chore(tofu): commit the state after applying <sha>`. That commit starts no further plan.

Rejecting the approval applies nothing. To plan `main` again later, for example after drift or a rejection, run
`gh workflow run tofu.yml --ref main`.

**Ask for one plan approval.** On the owner's route, every push to a ready pull request that changes anything
OpenTofu reads starts a new `plan (pull request)` that waits for approval, even a push that only changes `openspec/`, because `does it need a
plan?` looks at the whole pull request. So do everything that pushes before marking it ready: the review's fixes, the
archive (amended into the last commit, docs/pull-requests.md), and a rebase onto `main` once any apply in progress has committed its state. The queue tests the merge on top
of `main`, and `plan (main)` plans `main`'s current state either way; the rebase keeps the posted plan honest as
evidence.

**Push nothing once the plan is approved** (owner, 2026-12-07, after #521 and #527 each needed two approvals). Before
the plan reaches the owner, the worker has archived the change, run the full check (the size gate included) and put
every task's evidence in the branch. A task whose evidence is a plan, when the worker can't plan locally (it needs
the owner's Touch ID), is met by asking the owner to run `uv run scripts/tofu.py plan` in the worktree, not by pushing
and using CI's plan. A review nit that comes after the approval gets a reply on its thread naming a follow-up issue,
opened on the board, and no push. A must-fix that comes after it is still fixed: the worker tells the owner first,
since the push asks for a second approval.

**Watching the run.** On `main`, `tofu` starts after CI passes, so the CI run itself has no plan or apply jobs. Find
the run with `gh run list -R troupe-run/infrastructure -L 6 --json databaseId,name,event,headSha` and follow the one
named `tofu` for the merge's SHA. Tell the owner the run's link when it waits for them. Its `drift (out of band)` log
is the evidence that a declaration change cleared drift. A pull request's plan is one comment, edited in place on each
push: check the SHA in its heading, not its time.

**Reading the plan while `apply (main)` waits.** The run is still in progress, so `gh run view --log` refuses, and
`gh run download -n plan.txt` fails because the artifact isn't zipped. This works (the body is plain text despite
`/zip`; don't unzip it):

```sh
aid=$(gh api repos/troupe-run/infrastructure/actions/runs/<run>/artifacts --jq '.artifacts[]|select(.name=="plan.txt")|.id')
gh api repos/troupe-run/infrastructure/actions/artifacts/$aid/zip > <scratch>/plan.txt
```

**Why a member's plan needs no approval, and what still does.** A plan run holds the App's key and the state
passphrase, and a plan can run code. Agents push with your login, and the guard isn't a security boundary, so a rule
the pull request's own workflow could edit, or an environment any branch could name, would hand the secrets to any
pushed branch. Instead the plan runs from `main`'s workflow: it routes with `main`'s `scripts/plan_route.py`, and both
its environments are main-only, so no branch's own workflow can reach either, or even ask you to approve. Any `.tf`
change still waits for you, because OpenTofu code can read the process environment, credentials included
(`file("/proc/self/environ")`), and print it in an error in the public log: no rule over the code's text can be shown
to catch every way, so only data files take the member route, and `main`'s code reads no file whose name a data file
can set (design D3). Two things must stay as they are:
- **your org membership stays public**, or GitHub reports your pull requests as `CONTRIBUTOR` and every plan waits
  for you (it fails safe);
- **the Actions event policy** that lets `pull_request_target` run `tofu-pr-plan.yml` alone (GitHub blocks the event
  on public repositories otherwise) stays as declared. `scripts/oob.py` checks it (`oob/actions-policies.json`), and
  without it pull request plans fail to start. `scripts/tests/test_pull_request_target_policy.py` fails for any other
  workflow on the event, and for any delivered one, since the repositories it reaches hold no policy.

A read-only App for pull request plans was tried: it reads merge settings as missing and shows false changes on every
repository (owner, 2026-10-12: leave it as it is).

| Environment | Who may use it | Approval | Used by |
|---|---|---|---|
| `plan-pr` | `main` only | the owner, each run | a pull request's plan on the owner's route |
| `plan-pr-member` | `main` only | none | a member's pull request plan |
| `plan-main` | `main` only | none | the plan after a merge, and manual runs |
| `apply` | `main` only | the owner | the apply |

Each holds the same four secrets. OpenTofu declares the environments (`tofu/environments.tf`) but never their
values: the owner sets them from 1Password, so no value is printed or passes through a session:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# Each value is read once, and gh runs only once all four reads succeed, so a failed read can't set
# an empty secret.
pem=$(op read -n "op://troupe.run/troupe-run-infrastructure/private key") &&
  passphrase=$(op read -n "op://troupe.run/troupe-run-infrastructure tofu state/password") &&
  email=$(op read -n "op://troupe.run/troupe-run-infrastructure tofu state/billing email") &&
  cloudflare=$(op read -n "op://troupe.run/troupe-run-cloudflare-dns/credential") &&
  for env in plan-pr plan-pr-member plan-main apply; do
    printf '%s' "$pem" | gh secret set TF_VAR_github_app_pem --env "$env" -R troupe-run/infrastructure
    printf '%s' "$passphrase" | gh secret set TF_VAR_state_passphrase --env "$env" -R troupe-run/infrastructure
    printf '%s' "$email" | gh secret set TF_VAR_billing_email --env "$env" -R troupe-run/infrastructure
    printf '%s' "$cloudflare" | gh secret set TF_VAR_cloudflare_api_token --env "$env" -R troupe-run/infrastructure
  done
unset pem passphrase email cloudflare
```

Run it again after rotating any of them.

### Break-glass: applying from your machine

When CI can't apply (GitHub Actions down, or the workflow itself broken), apply locally. Do it only while no `tofu`
run is in progress: nothing locks the state between CI and your machine.

1. On a branch named after the change, `uv run scripts/tofu.py plan -out=change.tfplan`, and show the plan to the
   owner.
2. **After the owner approves it,** `uv run scripts/tofu.py apply change.tfplan`.
3. Commit the updated `tofu/terraform.tfstate` on that branch, and merge it through a pull request.

A local apply doesn't set delivered files' modes: only CI's apply job does. If your apply delivers a file whose mode
differs from its source's (a hook to a new repository, say), the next CI plan of `main` lists it, and its apply sets
it.

**If CI applied but couldn't commit the state,** the run fails and keeps the state as its `state-after-apply`
artifact. Download it (`gh run download <run> -n state-after-apply`), copy it over `tofu/terraform.tfstate` on a
branch, and merge that through a pull request.

**An apply can't delete a repository, but it can archive one and lose its labels.** `prevent_destroy` fails the plan
only while the repository's `module` block is there, refusing a `count = 0` or a change that would replace the
repository. Deleting `module "repo_<name>"` deletes that guard with it: the plan lists the repository and its labels,
ruleset and Dependabot settings as destroyed, and nothing refuses. Only reading the plan stops it. If it's applied,
`archive_on_destroy` archives the repository rather than deleting it, but the apply first deletes its labels, which
takes them off every issue and pull request, its ruleset, and its Dependabot alerts and security updates. To get it
back, unarchive it (`gh repo unarchive troupe-run/<name>`), restore its declaration and `import` blocks, and apply: the
repository is imported again and everything else is recreated, but issues and pull requests don't get their labels back.

To stop managing a repository but keep it, replace its `module` block with:

```hcl
removed {
  from = module.repo_<name>
  lifecycle {
    destroy = false
  }
}
```

The plan then shows it as "forget", with nothing destroyed.

**Unsetting the website's Pages settings can't disable it.** Destroying a Pages site turns Pages off and takes
https://troupe.run down, so the website's Pages site has `prevent_destroy` too, and removing its `pages` setting fails
the plan. Deleting `module "repo_website"` removes that guard with it, so read a plan for a destroyed
`github_repository_pages` before approving it. To stop managing the site but keep it serving, remove `pages` from
`module "repo_website"`, delete the `github_repository_pages` block (and the `pages` variable) from
`tofu/modules/repository/`, and add the block below. A `removed` block refuses an instance key such as `[0]`, and
refuses to run while the resource block still exists.

```hcl
removed {
  from = module.repo_website.github_repository_pages.this
  lifecycle {
    destroy = false
  }
}
```

**Adding a repository:** add it to the `troupe-run-infrastructure` App's installation first, and update the list in
`oob/README.md`. Without the App, OpenTofu sees only the repository's public view. A new repository gets the "protect
main" ruleset unless its `module` block sets `main_ruleset` to `app-only` or `none`. It gets Dependabot alerts and
security updates, secret scanning and push protection from the module too. Its dependency graph, which Dependabot
needs, is turned on by the org's code security configuration: add the repository to `oob/code-security.json` and
have the owner attach the configuration to it (`oob/README.md`).

## How main is protected

`.github` has a ruleset named "app only": nobody but the infrastructure App can change its `main`, not by a push and
not by merging a pull request, and the owner has no bypass. Its files are written from `org-profile/` here, so change
them there. The break-glass is the same as below: edit or disable the ruleset on GitHub, and the next plan restores it.

Every other managed repository has a ruleset named "protect main" on its default branch:
- **Changes reach `main` only through a pull request,** merged with a rebase. No approval is required. A direct push,
  a force-push, a merge commit and a squash are all refused, for the owner too. GitHub refuses to delete a default
  branch anyway.
- **A pull request merges only when its required checks pass.** Each repository's checks are listed in
  `tofu/required-checks.json`, as GitHub names them (`guard (workflow rules)`, not the workflow's job id `guard`), each
  pinned to the App that posts it, so a status of the same name posted by anything else doesn't count. A skipped job
  counts as passed. Here, the guard's OS and Python legs report through one `guard tests` job, each target's
  delivery preview through one `delivery preview` job, and in troupe its
  legs report through one `check` job: they run only when a pull request changes what they test, and a skipped
  matrix job reports under its unexpanded name, which no required check could match. A test checks this repository's list against its workflows; when you rename a job or
  change a matrix in troupe or the website, change the list here too, or their pull requests wait for a check that
  never reports.

  When a check becomes required, every pull request already open has never run it, so it can't merge. After the
  apply, give each one a fresh `pull_request` run: a push, or close and reopen; for Dependabot, comment
  `@dependabot rebase` (never close it); release-please's is rebuilt by the next push to troupe's `main`.
  `gh run rerun` doesn't help, since it reuses the workflow the run started with.
- **A ruleset pattern that matches nothing fails open.** `refs/heads/dependabot/**` matched no branch;
  `refs/heads/dependabot/**/*` does (#174). After adding or changing a pattern, check that
  `gh api repos/troupe-run/<repo>/rules/branches/<a real branch name>` lists its rules.
- **Where a repository's merge queue is on, a pull request lands through it** (`merge_queue` in
  `tofu/repositories.tf`; on in infrastructure, website and troupe, each turned on once its CI ran on the queue, and in
  claude-plugins from its adoption, since every check it requires reports on the queue). Merging adds
  it to the queue, which tests it on top of `main` and the pull requests ahead of it, then lands exactly the commit it
  tested, by rebase. Every required check must report on that commit, so each workflow behind one runs on
  `merge_group`; `plan (pull request)` reports there as skipped, without a second approval, since `main` is planned
  again after the merge. Strict up-to-date checks stay off: the queue catches two pull requests that break `main`
  together, without making every open pull request stale after each state commit or delivery.
- **The owner's bypass works only on pull requests.** An org admin can merge a PR past a rule that blocks it with
  `gh pr merge --rebase --admin` (or the checkbox in the UI), past failing or missing required checks too, and the
  ruleset's insights record it as a bypass. Where the queue is on, that merge skips the queue as well, so it's for
  emergencies, such as clearing a stuck queue. A normal merge is `gh pr merge <n>`, which queues the pull request
  (auto-merge is on wherever the queue is), or the "Merge when ready" button. The bypass doesn't allow a merge commit or a squash, and doesn't allow a
  direct push.
- **Break-glass:** an org owner can always edit or disable a ruleset on GitHub. The next plan shows the edit as
  drift, and an apply restores the declared ruleset. Follow it with a PR.

troupe and claude-plugins also each have a ruleset named "release branches" (`tofu/release.tf`): only the
`troupe-run-release` App can create or update a `release-please--*` branch, and the owner has no bypass. So in those
two a release branch's name says who wrote it, and the guard exempts it from its branch rule by that name alone
(`RELEASE_REPOSITORIES` in `scripts/guard_range.py`). Nowhere else reserves the name, so the exemption never holds in
another repository or for a fork's branch. Deletion isn't restricted, so GitHub's delete-on-merge removes the release
branch once its pull request merges, and release-please creates it again for the next release. The break-glass is the
same: edit or disable the ruleset on GitHub, and the next plan restores it.

After a CI apply, the App commits the encrypted state straight to this repository's `main`. Its ruleset lets the App
through for that, and only the App.

## Provider and GitHub behaviour

What OpenTofu and GitHub do here that their docs don't make obvious. Each cost a probe or a wrong plan.

- **Updating `github_repository` PATCHes the whole repository**, even for a provider-only attribute: it turned
  `homepage: null` into `""`. Prove a "no-op" repository update on a throwaway repository first.
- **`github_repository_file` reads a file's last commit message only on import.** After that, state holds the
  configured message and GitHub's history is never compared, so a delivery's message carries its content hash. A
  change to the message alone makes an empty commit.
- **Resources in one apply race.** A file delivered to a protected `main` must `depends_on` the repository's module,
  or it can land before the App's bypass and get a 409.
- **A required check follows the latest run of its name on the head.** A re-run started by editing the title is
  enough to block or unblock; no new commit is needed.
- **A ruleset with `deletion` and only an App as bypass also refuses GitHub's delete-on-merge**, so the branch stays.
- **`tofu init` and `tofu providers schema` in `tofu/` need the passphrase**, since they read the encrypted state.
  Look up a schema in a scratch directory instead.
- **When reading a plan by grep, grep every `~`, `+` and `-` line**, not one attribute.

## The state passphrase

The passphrase is in 1Password, as the item named in `tofu/secrets.env`. If it is lost, the state can be rebuilt:
- delete `tofu/terraform.tfstate`;
- set a new passphrase;
- run a plan and an apply. The import blocks in `tofu/imports.tf` re-adopt everything.

You lose time, not data.

## Delivering the guard

Each repository that receives the guard (troupe, the website and claude-plugins, `guard_targets` in
`tofu/guard_delivery.tf`) holds copies of the guard's files, delivered from this repo by the App straight to its
`main` (spec: `guard-delivery`). A change to the guard reaches them like any other change to the org, with one extra
condition:

1. Change the guard's source here, on the change's branch, with its tests.
2. **Merge it.** The pull request's `delivery preview` check has already run each changed target's own
   `scripts/check.py --delivery` on its `main` with the delivery written over it. The push to `main` runs it again
   ([docs/delivery-preview.md](docs/delivery-preview.md)). The `tofu` workflow plans the delivery only after that
   run, CI on all three OSes and `guard` have passed for that commit.
3. Read the plan, and approve the apply. Each changed file becomes one commit on each receiving repository's `main`,
   by the App, named `chore(guard): deliver <path> <content hash> from troupe-run/infrastructure`.
4. Check each receiving repository's `guard` and CI runs on those commits.

**A delivered file keeps its source's mode.** `github_repository_file` can't set one, so a file it creates is
`100644`, and git skips a hook that isn't executable. So each plan of `main`, and each pull request's plan, runs
`scripts/hook_modes.py plan`. It reads what is delivered from the saved plan, and lists each file in a receiving
repository whose mode isn't its source's here (`git ls-files -s`), including a hook this apply creates. A listed mode
is a change: the run waits for your approval even when OpenTofu has nothing to do. After the apply succeeds, the
apply job sets each mode as the App with `hook_modes.py apply`: one commit per repository, named
`chore(guard): set the mode of <paths> from troupe-run/infrastructure`, which keeps each file's content. It refuses,
writing nothing, if a listed file's content isn't what the plan read, and it never forces `main`. If it fails, the
run fails, and the next plan (daily at the latest) lists the modes again. The script's docstring has the details.

The probe showed how this behaves (design D3 and D8 of the `development-workflow` change):
- a receiving repository's ruleset lets only the App push to `main`; the owner's own push is still refused;
- a hand edit to a delivered file there fails that repository's `guard` check (`delivered-file`), and shows in the
  next plan, at the latest the next daily one, whose apply restores the file. The check catches mistakes, not
  forgery: a change that gets past it is drift like any other (docs/development-workflow.md, Known gaps);
- an unchanged file is never recommitted.

**Each target's `.claude/settings.json` is its own.** It holds the guard's hooks from this repository's
`.claude/settings.json` and the Claude Code plugins `tofu/claude-plugins.json` gives that repository. Change either,
then run `uv run scripts/claude_settings.py`, which writes this repository's file and each target's copy in
`tofu/claude-settings/` (docs/claude-plugins.md).

**To add a repository,** its `main` must first hold `openspec/`, a `scripts/check.py` that runs its checks and
accepts `--delivery` (its fast checks of the delivered files, for the delivery preview), and docs that say to install
uv, through its own pull request, and none of the delivered paths (spec: `guard-delivery`). Then
add it to `guard_targets` and `depends_on` and to `tofu/claude-plugins.json` (its entry lists every plugin in
`required`), run `uv run scripts/claude_settings.py`, give its module `app_bypass_id`, and require
`guard (workflow rules)` in `tofu/required-checks.json` (`scripts/tests/test_required_checks.py` fails without it).

**If a delivery breaks a repository,** fix the source here and deliver again: no hook there can block a delivery. A
person can also grant themselves a local override in a clone of it.

**To stop delivering to a repository,** in this order:
1. Drop `.github/guard-delivery.json` from its delivery, and apply. The App deletes it from that repository, which
   turns `delivered-file` off there. It has to go first, while the App can still push.
2. Replace its remaining delivery resources with `removed` blocks (see "Changing the org"). That leaves the files in
   the repository, which then change through its own workflow.
3. Remove it from `guard_targets` and `depends_on`, remove `app_bypass_id` from its module, and drop
   `guard (workflow rules)` from its required checks.

## Licence

[Apache-2.0](LICENSE). The troupe name, logo, mark and characters are trademarks of HPS.GD PTY LTD, and aren't
covered by the licence.
