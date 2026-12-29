# Outside OpenTofu's control

These parts of the org can't be managed by OpenTofu, so this directory declares them and
`scripts/oob.py` checks GitHub against the declarations. It only reads: it prints every
difference and exits 1 if there are any. Fix the difference on GitHub, or change the
declaration here in a pull request (design D6 in `openspec/changes/archive/2026-10-11-adopt-org/`).

A change to this directory alone runs `scripts/check.py --scope oob` before its commit and in CI: the tests tagged
`oob`, which are those that read a file here (`scripts/check-paths.toml`).

Checked against provider `integrations/github` 6.13.0 with `tofu providers schema` (2026-10-11).

| File | What it declares | Why OpenTofu can't manage it | Read with |
|---|---|---|---|
| `issue-types.json` | the org's issue types: name, description, colour, enabled | the provider has no resource or data source for issue types | `gh api orgs/troupe-run/issue-types` |
| org-profile/ (derived) | the files `troupe-run/.github` should hold: exactly the files under `org-profile/` | `github_repository_file` manages declared files only, so a file added by hand would never show in a plan | `gh api repos/troupe-run/.github/git/trees/main` |
| `app-installations.json` | each App installed in the org: its permissions and repository selection | the provider can't read installations as the App (403, design D9) | `gh api orgs/troupe-run/installations` |
| `org-settings.json` | org settings the provider has no attribute for: today, whether 2FA is required | `github_organization_settings` has no two-factor attribute | `gh api orgs/troupe-run` |
| `projects.json` | the org's projects: number, title, public, closed, short description, and the repositories each is linked to. The owner links one with `gh project link <n> --owner troupe-run --repo troupe-run/<repo>`; the guard leaves that to the owner. A linked repository needs `has_projects = true` in `tofu/repositories.tf`, or the project is hidden there (spec: repositories) | the provider supports only classic Projects; ours are Projects v2, and it can't link one to a repository | `gh api graphql` (`projectsV2`, with `repositories`) |
| `code-security.json` | the "troupe-run baseline" code security configuration: its settings, that it's the default for new public repositories, and the managed repositories it's attached to, each with its dependency graph on. A configuration added on GitHub is reported too. A dependency graph that can't be read is an error, never "off" (security-scanning design D7) | the provider has no resource for code security configurations, and nothing it can set turns a repository's dependency graph on, which Dependabot alerts need | `gh api orgs/troupe-run/code-security/configurations` (and `.../defaults`), `gh api repos/troupe-run/<repo>/code-security-configuration`, `gh api repos/troupe-run/<repo>/dependency-graph/sbom` (404: off) |
| `private-vulnerability-reporting.json` | each managed repository with private vulnerability reporting on, which the org's security policy asks reporters to use. A setting that can't be read, or comes back empty, is an error naming the repository, never "off" (repository-features design D4) | the provider has no resource or attribute for private vulnerability reporting | `gh api repos/troupe-run/<repo>/private-vulnerability-reporting` |
| `repository-features.json` | each managed repository's pull requests (off in `.github` only: only the App changes its `main`, and its files are written from `org-profile/` here, so a pull request there could never merge) and Sponsorships (off everywhere). A repository that can't be read, or comes back without either, is an error naming it (repository-features design D4a) | the provider has no attribute for either; GraphQL's `updateRepository` sets them, and the owner sets them on GitHub | `gh api graphql` (`repository(owner: "troupe-run", name: "<repo>") { hasPullRequestsEnabled hasSponsorshipsEnabled }`) |
| `discussion-categories.json` | troupe's discussion categories: name, slug and whether each takes answers. A category added, removed or changed by hand is reported; with discussions off there are none, so each reads as missing. The owner sets them in troupe's discussions on GitHub (repository-features design D5) | the provider has no resource for discussion categories, and no API creates or edits them | `gh api graphql` (`repository(owner: "troupe-run", name: "troupe")`, `discussionCategories`) |
| `tofu/labels/troupe.json` (derived) | the capability labels each spec in troupe's `openspec/specs/` names in its `Capability:` line, the first non-blank line of its Purpose: ``Capability: `cap:<name>`, `cap:<name>` ``, one or more labels in backticks, nothing after the last. A spec that names no label, a line in any other shape, and a label that isn't declared are each reported. One way: a label no spec names isn't reported, since a label can come before its spec. The fix is a pull request adding the label, or a fix to the spec in troupe (spec: labels) | OpenTofu manages the labels but can't read troupe's files | `gh api repos/troupe-run/troupe/contents/openspec/specs`, then each `<name>/spec.md` |
| `tofu/milestones.json` (derived) | the release milestones on each listed repository: any milestone, open or closed, whose title isn't declared is reported. One way: a declared milestone that's missing or different shows in the plan, since OpenTofu manages it (spec: milestones) | `github_repository_milestone` manages declared milestones only, so one made by hand would never show in a plan | `gh api "repos/troupe-run/<repo>/milestones?state=all"` |
| `tofu/labels/troupe.json` (derived) | the troupe roadmap board's `Capability` field: a single select whose options are exactly the declared `cap:*` names without the prefix, each with its label's description. Both ways: a label with no option, and an option with no label, are each reported, and so is an option whose description isn't its label's. The owner adds and removes options in the field's settings on GitHub. Their descriptions are set by `scripts/board_options.py` in the `tofu` workflow: the plan of `main` lists them for approval, and the `board` job sets them after the apply, sending every option back with its id (spec: labels) | the provider supports only classic Projects, and changing a field's options is owner-only in the guard | `gh api graphql` (`projectV2(number: 1)`, `field(name: "Capability")`, each option's `name` and `description`) |
| `actions-policies.json` | the Actions event policies that apply to infrastructure, its own and any set at the org level: exactly one, "pull request plan", allowing `pull_request_target` for `.github/workflows/tofu-pr-plan.yml` alone. GitHub blocks that event on public repositories without a policy, and `tofu-pr-plan.yml` plans pull requests through it, from `main`'s copy (spec: oob-drift; plan-pr-members design D6). A missing, widened or extra policy is reported, and a read that fails is an error naming the token and its permission, never "no policy". CI reads them with the job's policy token (below). The owner creates it with the `gh api` command in that design | the provider has no resource for Actions policies | `gh api "repos/troupe-run/infrastructure/actions/policies?has_parents=true"`, then each policy's `_links.self.href` (the list answers null conditions and rules), with `-H "X-GitHub-Api-Version: 2026-03-10"` |
| `troupe-spec-purposes.json` | for each troupe spec, by its folder name, its Purpose without the `Capability:` line, verbatim. The descriptions of the labels it names were written from it. A Purpose that has changed, a spec with nothing recorded, and a record with no spec are each reported, naming the spec's labels. A change to the `Capability:` line alone isn't (spec: labels) | OpenTofu manages the descriptions but can't read troupe's specs to tell when one is out of date | the same `spec.md` reads as the row above |

**The code security configuration's limits on our plan.** GitHub refuses a configuration that sets `code_security`
or `secret_protection`, even to `not_set` ("only available on an unbundled Advanced Security plan"), and needs
`advanced_security: enabled` whenever secret scanning is on, which is free for public repositories.
`secret-scanning/scan-history` returns 404, so list the alerts instead. A repository that isn't attached returns 204
with no body from `code-security-configuration`. Saving the configuration in GitHub's UI ("Advanced Security", which
needs its Update button) also turned `secret_scanning_validity_checks` and `secret_scanning_extended_metadata` on, so
the owner changes it with `gh api -X PATCH orgs/troupe-run/code-security/configurations/<id> -f <field>=<value>`, then
runs `scripts/oob.py`.

**A new capability's label** is added by the steps in
[docs/standard-changes.md](../docs/standard-changes.md#a-capability-label), as a standard change. It gets a
description of 100 characters or fewer that says what the capability covers
(`scripts/tests/test_labels.py` refuses one that only repeats the name). A label's description covers every troupe
spec that names it, so write it from those specs' Purposes. If nothing in troupe defines it yet, the description is
`TBD`. **A new troupe spec** gets its Purpose recorded here by its folder name, without the `Capability:` line and with
its whitespace collapsed. When `oob.py` reports a changed Purpose, review the descriptions of the labels it names
against the new text, and update the descriptions and the record together.

Run it with your own `gh` login, which needs read access to the org:

```
uv run scripts/oob.py
```

Run it alongside every plan of a pull request, and quote its output in the pull request: CI doesn't run it on pull
requests.

**The infrastructure App's "Issue types: read" and "Projects: read"** (organisation permissions, granted by the
owner on 2026-10-18) are what let CI read the org's issue types and projects. Nothing else uses them. They're
declared in `app-installations.json`.

**CI runs it too,** in `tofu.yml`'s `drift (out of band)` job, whenever `main` is planned: daily at 06:17 UTC, after CI
passes on a merge, and on `gh workflow run tofu.yml --ref main`. The job runs `uv run scripts/oob.py --ci` in the
`plan-main` environment, with an installation token of the infrastructure App that can only read (spec: oob-drift). The
Actions policies are the exception: GitHub lets only Administration write read a repository's policies, so the job mints
a second token, infrastructure only with Administration write and nothing else, and passes it as `OOB_POLICIES_TOKEN`.
`oob.py` sends it only the policy reads, each a GET, and no other step gets it; tests hold both (drift-policy-token
design D1-D4). `--ci` refuses to start without it. A hand run without it reads the policies with your `gh` login, like
everything else. It runs every check a hand run does, App installations included. A difference, or a check it couldn't
read, fails the job, and the run's summary lists each one with the checks it ran. Which repositories each App is
installed on is still unreadable to any token, so the table below stays confirmed by hand.

**How a failure reaches you.** GitHub emails a failed scheduled run to whoever last changed the workflow's `cron`
line, and a failed run after a merge to whoever's push started it, but only if their notification settings send
failed Actions runs (Settings → Notifications → Actions). The `cron` line was last changed by the owner. A change to
it moves the emails to whoever makes that change, so keep it the owner's, or check the setting again
(run-oob-check-daily design D5).

## Not managed

These have no API, so neither OpenTofu nor `oob.py` can see them. They're set on GitHub's website, and a change
there goes unseen (repository-features design D9).

| Setting | Why it isn't managed |
|---|---|
| The Releases, Packages and Deployments panels on a repository's home page | set in the home page's "About" settings on GitHub's website only; no REST field, and no field of GraphQL's `Repository` or `UpdateRepositoryInput`, reads or writes them (checked 2026-10-28) |
| Whether a discussion category is announcement-only | GraphQL reads a category's name, slug and whether it takes answers, but not its format |
| Forking | not a choice: GitHub doesn't let a public repository turn forking off, so `allow_forking` stays `true` |

## App tokens in workflows

`actions/create-github-app-token` grants only the `permission-*` inputs a step lists, once it lists any. So a
permission added to an App here also goes into every step that mints its token with a list, or the run gets a 403
(#238). The action reads every `INPUT_PERMISSION-*` variable, so a permission its `action.yml` doesn't declare goes
in the step's `env:` (`INPUT_PERMISSION-ISSUE-TYPES: read`), where the runner doesn't warn; removing it takes the
permission away (#428, #429, #556; `test_app_token_inputs.py`). A token change in a main-only environment
is proven only by a run on `main`; a local check with the owner's `gh` login proves nothing about it.

## Which repositories each App is installed on (confirmed by hand)

No token this repo can hold is allowed to read these lists: the App's own installation token, `gh`'s OAuth token and
a classic personal access token (even with `repo`) were all refused with a 403 on 2026-10-11 (design D9). So the
lists below are checked by hand in each App's settings, by any change that adds, removes or depends on a repository
(spec: teams-and-access).

| App | Repositories | Confirmed |
|---|---|---|
| `troupe-run-infrastructure` | `troupe`, `.github`, `infrastructure`, `website`, `claude-plugins`, `workspace` | 2026-10-11, owner; `claude-plugins` 2026-12-06, owner (#488, #494); `workspace` 2026-12-28, by its first apply (#696) |
| `dco` | `troupe`, `.github`, `infrastructure`, `claude-plugins`, `workspace` | 2026-10-11, owner; `claude-plugins` 2026-12-06, owner (#488, #494); `workspace` 2026-12-29, owner (#695) |
| `troupe-run-release` | `troupe`, `claude-plugins` | 2026-10-13, owner; `claude-plugins` 2026-12-07, owner (#521, #528) |
| `troupe-run-board` | none | 2026-10-18, by the App's own token (`GET /installation/repositories` returned `[]`) |
| `troupe-run-docs` | `website` | 2026-10-19, by the App's own token (`GET /installation/repositories` returned `website` only) |
| `troupe-run-dependabot` | `troupe`, `infrastructure`, `website`, `claude-plugins` | 2026-10-27, by the App's own token (`GET /installation/repositories`); `claude-plugins` 2026-12-06, owner (#494) |
| `troupe-run-review` | `troupe`, `infrastructure`, `website`, `claude-plugins` | 2026-10-26, owner; `claude-plugins` 2026-12-06, owner (#494) |
| `troupe-run-dispatch` | `infrastructure` | 2026-10-27, by the App's own token (`GET /installation/repositories`) |
| `troupe-run-test-quality` | `troupe`, `infrastructure`, `website` | 2026-11-18, owner |
| `troupe-run-merge` | `troupe`, `infrastructure`, `website`, `claude-plugins` | 2026-11-19, owner (a probe repository was added for an hour, then deleted); `claude-plugins` 2026-12-06, owner (#494) |

A repository the infrastructure App isn't installed on shows only its public view to OpenTofu (merge settings read as
off, no security settings), so the first plan after adding one will show that it's missing from this list.

## Governing claude-plugins (the owner's steps, #494)

claude-plugins receives the guard and Claude's review, and is judged by auto-merge and `dependabot-issues`
(govern-claude-plugins). Each of these runs with an App's token, so the Apps reach it first. In this order:

1. **Before the pull request merges.** `auto-merge.yml` mints the merge App's token for claude-plugins from the first
   run after the merge, and fails for every repository until the App is installed there.
   - In the org's settings, under GitHub Apps, add `claude-plugins` to the installations of `troupe-run-merge`,
     `troupe-run-dependabot` and `troupe-run-review` ("Only select repositories"). Don't add it to
     `troupe-run-dispatch`: claude-plugins's dispatcher mints a token for infrastructure's installation.
   - Confirm that `troupe-run-infrastructure` and `dco` already list it (#488 left both to confirm).
   - Widen the review's two org secrets to it, by running both commands in "The review App and the Claude token"
     below, which name four repositories, and check each lists exactly those four.
   - Record each confirmation's date in the table above, in place of "to be confirmed".
2. **Approve the plan of `main`** once the pull request merges. It requires `check`, `guard (workflow rules)` and
   `claude review completed` on claude-plugins, delivers the guard's files and `.github/dependabot.yml` there, and
   creates its `dependabot-dispatch` environment.
3. **After the apply,** set `DISPATCH_APP_PRIVATE_KEY` in that environment with the command in "The dispatch App"
   below (it sets all three; setting troupe's and website's again changes nothing), and check it by name.

If the apply lands before step 1 is done, every claude-plugins pull request waits on `claude review completed`, and
the review fails naming its missing credential. Until step 3 is done, a Dependabot run there starts a dispatcher run that fails, and
the daily `dependabot-issues` backstop gives its pull requests their issues instead.

## Releasing claude-plugins (the owner's steps, #521)

claude-plugins' plugins are released by release-please, as troupe's packages are (owner, 2026-12-06), with the same
App and key (release-claude-plugins design D2). `tofu/release.tf` gives claude-plugins its `release` environment, the
client-ID variable and the "release branches" ruleset, whose only bypass is the App. In this order:

1. **Before approving the plan of `main`.** In the org's settings, under GitHub Apps, add `claude-plugins` to
   `troupe-run-release`'s installation ("Only select repositories", keeping `troupe`). Its permissions don't change,
   so `app-installations.json` doesn't either. Done 2026-12-07; the date is recorded in the table above.
2. **Approve the plan of `main`** once the pull request merges. It creates claude-plugins' `release` environment, its
   `main` policy, `RELEASE_APP_CLIENT_ID`, the "release branches" ruleset and release-please's two labels, and delivers
   `scripts/guard.py` to troupe, website and claude-plugins with claude-plugins' release branches exempt.
3. **After the apply,** set `RELEASE_APP_PRIVATE_KEY` in claude-plugins' `release` environment with the second
   command in "Its key" below, and check it by name.

claude-plugins' own release-please config and workflow come after step 3, in that repository. Until then nothing
there mints the App's token, so nothing fails in between.

## The release App (set up by hand)

The release workflows of troupe (troupe-run/troupe#23) and claude-plugins (#521) open release pull requests with the
`troupe-run-release` App's token, because a pull request opened with `GITHUB_TOKEN` starts no workflows (spec:
release-credentials). GitHub has no API for creating an App, and OpenTofu never holds a secret, so these steps are the
owner's. The App's ID, client ID and bot user ID are recorded on #34. `tofu/release.tf` declares the `release`
environment and the client-ID variable in both repositories.

**Creating it** (done 2026-10-13). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-release`, installable only on this account, webhook off;
- repository permissions: contents, issues and pull requests read and write, metadata read. No organisation or
  account permissions;
- install it on `troupe` only, and add its row to the table above. claude-plugins was added on its own
  ("Releasing claude-plugins" above).

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in `tofu/release.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-release` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once a
repository's `release` environment exists (after the apply that creates it), set the secret there. Nothing is
printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, so a failed read can't set an empty secret.
key=$(op read -n "op://troupe.run/troupe-run-release/private key") &&
  printf '%s' "$key" | gh secret set RELEASE_APP_PRIVATE_KEY --env release -R troupe-run/troupe
unset key
```

The same for claude-plugins:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, so a failed read can't set an empty secret.
key=$(op read -n "op://troupe.run/troupe-run-release/private key") &&
  printf '%s' "$key" | gh secret set RELEASE_APP_PRIVATE_KEY --env release -R troupe-run/claude-plugins
unset key
```

Check it by name, never by value:

```sh
gh api repos/troupe-run/troupe/environments/release/secrets --jq '.secrets[].name'
gh api repos/troupe-run/claude-plugins/environments/release/secrets --jq '.secrets[].name'
```

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run both
commands above again, for troupe and for claude-plugins. Then delete the old key in the App's settings. A release run
between the two steps still works, because both keys are valid until the old one is deleted.

**The infrastructure App's "Variables: write"** was granted for this (2026-10-13), so OpenTofu can write
`RELEASE_APP_CLIENT_ID`. It's declared in `app-installations.json`.

## The board App (set up by hand)

website's weekly link check opens its "Broken external links" issue, this repository's schedule watch its
"Scheduled workflows stopped running" issue, and each repository's weekly dependency report its "Dependency
advisories" issue, with `GITHUB_TOKEN`, and `dependabot-issues` opens an issue for each
Dependabot pull request with the `troupe-run-dependabot` App's token. Neither token can write to an org project. In
each, a job of its own adds the issue to the troupe roadmap board with the `troupe-run-board` App's token instead
(spec: board-credentials, quality-gates; #59, #60, #172, #324). `tofu.yml`'s board job uses the same token to set the board's `Capability`
options' descriptions after an approved apply (spec: labels). GitHub has no API for creating an App, and OpenTofu never
holds a secret, so these steps are the owner's. The App's IDs are recorded on #59. `tofu/board.tf` declares a `board`
environment and the client-ID variable on website, infrastructure and troupe.

**Creating it** (done 2026-10-18). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-board`, installable only on this account, webhook off;
- organisation permission "Projects: read and write", and nothing else: no repository or account permissions;
- install it with "Only select repositories" and select none. It reads the public issues it adds without being
  installed on their repository, so the table above lists none (add-link-issue-to-board design D6). If website goes
  private, adding its issues fails, and the App would need website and "Issues: read".

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in `tofu/board.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-board` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the `board`
environment exists in a repository (after the apply that creates it), set the secret there. Nothing is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, so a failed read can't set an empty secret.
key=$(op read -n "op://troupe.run/troupe-run-board/private key") &&
  printf '%s' "$key" | gh secret set BOARD_APP_PRIVATE_KEY --env board -R troupe-run/website &&
  printf '%s' "$key" | gh secret set BOARD_APP_PRIVATE_KEY --env board -R troupe-run/infrastructure &&
  printf '%s' "$key" | gh secret set BOARD_APP_PRIVATE_KEY --env board -R troupe-run/troupe
unset key
```

Check each by name, never by value:

```sh
gh api repos/troupe-run/website/environments/board/secrets --jq '.secrets[].name'
gh api repos/troupe-run/infrastructure/environments/board/secrets --jq '.secrets[].name'
gh api repos/troupe-run/troupe/environments/board/secrets --jq '.secrets[].name'
```

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run the two
commands above again, for every repository they name. Then delete the old key in the App's settings. A run between the two steps still works, because
both keys are valid until the old one is deleted.

## The docs App (set up by hand)

troupe's workflows start the website's docs build on every push to troupe's `main` and every new `troupe-v*` tag
(troupe-run/troupe#120). A run's `GITHUB_TOKEN` covers only its own repository, so the job that sends the trigger
mints the `troupe-run-docs` App's token, which can start a `workflow_dispatch` run on website and write nothing there
(spec: docs-build-credentials, #109). GitHub has no API for creating an App, and OpenTofu never holds a secret, so
these steps are the owner's. The App's IDs are recorded on #109. `tofu/docs.tf` declares a `docs` environment and the
client-ID variable on troupe. The sending step and the website's side are troupe-run/website#23's.

The same App's token also rebuilds the site when `tofu/milestones.json` changes on infrastructure's `main`
(`.github/workflows/milestones-notice.yml`, spec: milestones, #124). So `tofu/docs.tf` declares the same environment
and variable on infrastructure, and the key is set there too (rebuild-site-on-milestones design D1).

**Creating it** (done 2026-10-19). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-docs`, installable only on this account, webhook off;
- repository permission "Actions: read and write", and nothing else: no organisation or account permissions. GitHub
  adds "Metadata: read";
- install it with "Only select repositories" and select `website` only. It needn't be installed on troupe: the run
  mints a token for website's installation.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in `tofu/docs.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-docs` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the `docs`
environment exists on troupe and on infrastructure (after the apply that creates each), set the secret in both.
Nothing is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, so a failed read can't set an empty secret.
key=$(op read -n "op://troupe.run/troupe-run-docs/private key") &&
  printf '%s' "$key" | gh secret set DOCS_APP_PRIVATE_KEY --env docs -R troupe-run/troupe &&
  printf '%s' "$key" | gh secret set DOCS_APP_PRIVATE_KEY --env docs -R troupe-run/infrastructure
unset key
```

Check each by name, never by value:

```sh
gh api repos/troupe-run/troupe/environments/docs/secrets --jq '.secrets[].name'
gh api repos/troupe-run/infrastructure/environments/docs/secrets --jq '.secrets[].name'
```

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run the two
commands above again, for every repository they name. Then delete the old key in the App's settings. A run between the two steps still works, because
both keys are valid until the old one is deleted.

## The test-quality App (set up by hand)

`.github/workflows/mutation.yml` keeps one `test-quality` issue per module whose mutation score is under its threshold
or below its baseline, in troupe, website and infrastructure (spec: mutation-testing, mutation-issue-credentials,
#325). `GITHUB_TOKEN` can't write the other repositories, so the run writes with the `troupe-run-test-quality` App's
token, which can write issues and nothing else. GitHub has no API for creating an App, and OpenTofu never holds a
secret, so these steps are the owner's. `tofu/test_quality.tf` declares the `mutation-issues` environment on
infrastructure. The board card is added with the board App's token, in the `board` environment.

**Creating it.** In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-test-quality`, installable only on this account, webhook off. The script trusts only issues by
  `troupe-run-test-quality[bot]`, so a different name means changing `APP` in `scripts/mutation_issues.py` too;
- repository permission "Issues: read and write", and nothing else: no organisation or account permissions. GitHub
  adds "Metadata: read". Setting an issue's type needs nothing more. The workflow's token asks for each permission by
  name, and `scripts/check.py` holds it to `app-installations.json`, so a permission added here needs the workflow
  too (#238);
- install it with "Only select repositories" and select `troupe`, `infrastructure` and `website`.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in
`tofu/test_quality.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-test-quality` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the
`mutation-issues` environment exists on infrastructure (after the apply that creates it), set the secret. Nothing is
printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, and only if it's PKCS#1 or PKCS#8 (create-github-app-token refuses OpenSSH).
key=$(op read -n "op://troupe.run/troupe-run-test-quality/private key") &&
  case "$key" in "-----BEGIN RSA PRIVATE KEY-----"*|"-----BEGIN PRIVATE KEY-----"*) ;; *) false ;; esac &&
  printf '%s' "$key" | gh secret set TEST_QUALITY_APP_PRIVATE_KEY --env mutation-issues -R troupe-run/infrastructure
unset key
```

Check it by name, never by value:

```sh
gh api repos/troupe-run/infrastructure/environments/mutation-issues/secrets --jq '.secrets[].name'
```

## The Dependabot issues App (set up by hand)

`.github/workflows/dependabot-issues.yml` gives every Dependabot pull request in troupe, website, infrastructure and
claude-plugins its issue, and adds `Closes #<n>` to the pull request's description (spec: dependency-updates,
dependabot-issue-credentials, #172). `GITHUB_TOKEN` can't write the other repositories, and its edits start no workflow,
so the closing line wouldn't re-run `guard`. So the run writes with the `troupe-run-dependabot` App's token, which can
write issues and pull requests' descriptions, and can't push or merge (probed 2026-10-27: both refused with 403). GitHub
has no API for creating an App, and OpenTofu never holds a secret, so these steps are the owner's. The App's IDs are
recorded on #172. `tofu/dependabot_issues.tf` declares a `dependabot-issues` environment and the client-ID variable on
infrastructure. The board card is added with the board App's token, in the `board` environment.

**Creating it** (done 2026-10-27). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-dependabot`, installable only on this account, webhook off. The script trusts only issues by
  `troupe-run-dependabot[bot]`, so a different name means changing `APP` in `scripts/dependabot_github.py` too;
- repository permissions "Issues: read and write", "Pull requests: read and write" and "Dependabot alerts: read",
  and nothing else: no organisation or account permissions. GitHub adds "Metadata: read". Setting an issue's type
  needs nothing more. The alerts tell a security update from a version update, since only a security update's issue
  gets a milestone (added 2026-10-30, needed-for-milestones design D2). The `dependabot-issues` workflow's token asks
  for each of these by name, and `scripts/check.py` holds it to `app-installations.json`, so a permission added here
  needs the workflow too (#238);
- install it with "Only select repositories" and select `troupe`, `infrastructure`, `website` and `claude-plugins`.
  The run's token names no repositories, so it covers exactly these.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in
`tofu/dependabot_issues.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-dependabot` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the
`dependabot-issues` environment exists on infrastructure (after the apply that creates it), set the secret. Nothing
is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, and only if it's PKCS#1 or PKCS#8 (create-github-app-token refuses OpenSSH).
key=$(op read -n "op://troupe.run/troupe-run-dependabot/private key") &&
  case "$key" in "-----BEGIN RSA PRIVATE KEY-----"*|"-----BEGIN PRIVATE KEY-----"*) ;; *) false ;; esac &&
  printf '%s' "$key" | gh secret set DEPENDABOT_APP_PRIVATE_KEY --env dependabot-issues -R troupe-run/infrastructure
unset key
```

Check it by name, never by value:

```sh
gh api repos/troupe-run/infrastructure/environments/dependabot-issues/secrets --jq '.secrets[].name'
```

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run the
command above again. Then delete the old key in the App's settings. A run between the two steps still works, because
both keys are valid until the old one is deleted.

## The dispatch App (set up by hand)

When Dependabot acts in troupe, website or claude-plugins, `.github/workflows/dependabot-dispatch.yml` there starts
infrastructure's `dependabot-issues` (spec: dependency-updates, dependabot-dispatch-credentials, #195). A run's
`GITHUB_TOKEN` covers only its own repository, so the dispatcher mints the `troupe-run-dispatch` App's token. That token
can start a `workflow_dispatch` run on infrastructure. It can't write contents, change an issue or pull request, or act
in another repository (probed 2026-10-27, each refused with 403). Like any account, it can open a new issue in a public
repository, which needs no permission. GitHub has no API for creating an App, and OpenTofu never holds a secret, so
these steps are the owner's. The App's IDs are recorded on #195. `tofu/dependabot_dispatch.tf` declares a
`dependabot-dispatch` environment and the client-ID variable on troupe, website and claude-plugins.

**Creating it** (done 2026-10-27). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-dispatch`, installable only on this account, webhook off;
- repository permission "Actions: read and write", and nothing else: no organisation or account permissions. GitHub
  adds "Metadata: read";
- install it with "Only select repositories" and select `infrastructure` only. It isn't installed on troupe,
  website or claude-plugins: their runs mint a token for infrastructure's installation.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in
`tofu/dependabot_dispatch.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-dispatch` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the
`dependabot-dispatch` environment exists on troupe, website and claude-plugins (after the apply that creates each), set
the secret in each. Nothing is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, and only if it's PKCS#1 or PKCS#8 (create-github-app-token refuses OpenSSH).
key=$(op read -n "op://troupe.run/troupe-run-dispatch/private key") &&
  case "$key" in "-----BEGIN RSA PRIVATE KEY-----"*|"-----BEGIN PRIVATE KEY-----"*) ;; *) false ;; esac &&
  printf '%s' "$key" | gh secret set DISPATCH_APP_PRIVATE_KEY --env dependabot-dispatch -R troupe-run/troupe &&
  printf '%s' "$key" | gh secret set DISPATCH_APP_PRIVATE_KEY --env dependabot-dispatch -R troupe-run/website &&
  printf '%s' "$key" | gh secret set DISPATCH_APP_PRIVATE_KEY --env dependabot-dispatch -R troupe-run/claude-plugins
unset key
```

Check each by name, never by value:

```sh
gh api repos/troupe-run/troupe/environments/dependabot-dispatch/secrets --jq '.secrets[].name'
gh api repos/troupe-run/website/environments/dependabot-dispatch/secrets --jq '.secrets[].name'
gh api repos/troupe-run/claude-plugins/environments/dependabot-dispatch/secrets --jq '.secrets[].name'
```

Until each is set, a Dependabot run in that repository starts a dispatcher run that fails, and a later run, the daily
backstop at the latest, reports any pull request it left without its issue or closing line.

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run the
command above again. Then delete the old key in the App's settings.

## The merge App (set up by hand)

`.github/workflows/auto-merge.yml` queues the pull requests that pass the safe-PR rule (spec: auto-merge,
merge-credentials; #319, #320). It mints the `troupe-run-merge` App's token to read the governed
repositories' pull requests, checks, issues, runs and variables, to comment on and label pull requests, and to add
them to or take them out of the merge queue. Issues write lets a pull request it queued close its issues: the queue
merges as the App (#550).

Queueing needs contents write, and contents write also lets the token push a branch. It can't change `main` except
through the queue, change a variable, or merge directly (probed 2026-11-19, auto-merge design D10). Auto-merge never
queues a pull request with a bot's commit, or a head someone other than its author pushed (design D12). GitHub has no
API for creating an App, and OpenTofu never holds a secret, so these steps are the owner's. `tofu/auto_merge.tf`
declares the `auto-merge` environment on infrastructure and the client-ID variable.

**Creating it** (done 2026-11-19, App ID 5832075). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-merge`, installable only on this account, webhook off;
- repository permissions:
  - "Pull requests: read and write";
  - "Contents: read and write";
  - "Merge queues: read and write";
  - "Issues: read and write" (read until #550);
  - "Checks", "Actions" and "Variables": read;
  - no organisation or account permissions. GitHub adds "Metadata: read";
- install it with "Only select repositories" and select `troupe`, `infrastructure`, `website` and `claude-plugins`:
  the repositories in `REPOSITORIES` (`scripts/auto_merge.py`), which its token names. Until it's installed on each,
  every run fails at minting its token.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID goes in `tofu/auto_merge.tf`.

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-merge` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. Once the
`auto-merge` environment exists on infrastructure (after the apply that creates it), set the secret there and only
there. Nothing is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, and only if it's PKCS#1 or PKCS#8 (create-github-app-token refuses OpenSSH).
key=$(op read -n "op://troupe.run/troupe-run-merge/private key") &&
  case "$key" in "-----BEGIN RSA PRIVATE KEY-----"*|"-----BEGIN PRIVATE KEY-----"*) ;; *) false ;; esac &&
  printf '%s' "$key" | gh secret set MERGE_APP_PRIVATE_KEY --env auto-merge -R troupe-run/infrastructure
unset key
```

Check it by name, never by value:

```sh
gh api repos/troupe-run/infrastructure/environments/auto-merge/secrets --jq '.secrets[].name'
```

Until it's set, every auto-merge run fails at minting its token, and nothing is queued or commented.

**Rotating the key.** Generate a new key in the App's settings, replace the 1Password item's key with it, and run the
command above again. Then delete the old key in the App's settings.

**Switching it off.** Set a repository's `AUTO_MERGE` to `off` in `tofu/auto_merge.tf` by pull request. As the
break-glass, set it on GitHub (Settings, Secrets and variables, Actions, Variables), and the next plan shows the
difference.

## The review App and the Claude token (set up by hand)

`.github/workflows/claude-review.yml` reviews each member's pull request in troupe, infrastructure, website and
claude-plugins with Claude (spec: pr-review, #154). It needs two credentials, and OpenTofu never holds a secret, so
these steps are the owner's. Its comments come from `troupe-run-review[bot]`: the run writes only with tokens for the
`troupe-run-review` App. The job Claude runs in mints one that can read code and write on pull requests and nothing
else. The job that resolves review conversations, which needs contents write, mints one that can also write contents;
Claude never runs there (review-findings-by-severity design D4a). It doesn't use Anthropic's Claude GitHub App, whose
token can write contents in the job Claude runs in, whatever the workflow asks for (claude-pr-review design D1).

**Creating the App** (done 2026-10-26). In the org's settings, under GitHub Apps, create a new App:
- name `troupe-run-review`, installable only on this account, webhook off;
- repository permissions "Contents: read and write" and "Pull requests: read and write", and nothing else; GitHub
  adds "Metadata: read". No organisation or account permissions. Contents was read only until 2026-10-28, when
  resolving conversations needed write (owner, #194); widening it needs the org to accept the change on the
  installation;
- install it with "Only select repositories" and select `troupe`, `infrastructure`, `website` and `claude-plugins`,
  and add its row to the table above.

Its installation is checked by `oob.py` against `app-installations.json`. Its client ID isn't secret, and it's
written in the workflow (`client-id`), so a pull request's run can use it before its merge (design D3).

**Its key.** Generate a private key in the App's settings. Store it in 1Password as an SSH Key item named
`troupe-run-review` in vault `troupe.run`, by importing the downloaded `.pem`, then delete the file. It's an org
secret visible to the four repositories only: not in an environment, because the pull request runs that need it
aren't on `main`. Any member's pull request run can reach it, which gives contents and pull request write on
four public repositories: a member who edits the workflow in a pull request could mint a token that pushes. A member
can push already, and the guard refuses an agent's edit of a delivered file (#47). Nothing is printed:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the key, and only if it's PKCS#1 or PKCS#8 (create-github-app-token refuses OpenSSH).
key=$(op read -n "op://troupe.run/troupe-run-review/private key") &&
  case "$key" in "-----BEGIN RSA PRIVATE KEY-----"*|"-----BEGIN PRIVATE KEY-----"*) ;; *) false ;; esac &&
  printf '%s' "$key" | gh secret set REVIEW_APP_PRIVATE_KEY --org troupe-run \
    --visibility selected --repos troupe,infrastructure,website,claude-plugins
unset key
```

**The Claude token.** Run `claude setup-token` and sign in as the account the reviews are billed to. It prints a token
that lasts a year (the current one expires about 2027-10-26). Store it in 1Password as an API Credential item named
`troupe-run-claude-review`, field `credential`, in vault `troupe.run`. It's billed to that account's subscription and
shares its usage limits. Set it the same way:

```sh
export OP_ACCOUNT=l-a-u.1password.com
# gh runs only once op has read the token, so a failed read can't set an empty secret.
token=$(op read -n "op://troupe.run/troupe-run-claude-review/credential") &&
  printf '%s' "$token" | gh secret set CLAUDE_CODE_OAUTH_TOKEN --org troupe-run \
    --visibility selected --repos troupe,infrastructure,website,claude-plugins
unset token
```

Check each by name, never by value. Each should list exactly `claude-plugins`, `infrastructure`, `troupe` and `website`:

```sh
gh api orgs/troupe-run/actions/secrets/REVIEW_APP_PRIVATE_KEY/repositories --jq '.repositories[].name'
gh api orgs/troupe-run/actions/secrets/CLAUDE_CODE_OAUTH_TOKEN/repositories --jq '.repositories[].name'
```

**Rotating them.** For the key: generate a new one in the App's settings, replace the 1Password item's key, run its set
command, then delete the old key in the App's settings. For the token: before it expires, run `claude setup-token`
again, replace the 1Password item's credential, and run its set command. A missing or expired credential fails the
review, and so its required check `claude review completed`: no member's pull request in troupe, infrastructure, website
or claude-plugins can merge until the credential is set and each run re-run (`gh run rerun <id>`, named in the check),
or the owner bypasses the rules (review-completed-check, #242).

## troupe.run's DNS (set up by hand)

troupe.run is registered at Gandi and served by Cloudflare. `tofu/dns.tf` manages its records (spec: dns). The zone,
the token and the nameservers are set up by hand, because managing them would need an account-wide token, or Gandi's
dormant provider (manage-dns-as-code design D1, D2). Done 2026-10-17.

**The account.** Cloudflare account `troupe.run` (`32b1f418aad2938f5d7dc5a8ad51226c`), on the free plan, holds only
troupe-run's zones. hps.gd's zones go in a separate account, so no token or member made for them can reach troupe.run.
Two-factor login is required on it, and on the Gandi account that holds the registration: either login can repoint
troupe.run without a plan.

**The zone.** `troupe.run` (`f716f063a26f15bcfcecd62791cdd202`). Cloudflare's scan copied Gandi's ten records when it
was added, and the owner added the Pages verification record; all eleven were imported, not recreated. Its settings
are Cloudflare's defaults, except Universal SSL, which `tofu/dns.json` declares off: nothing is proxied, so they don't
touch the site. With Universal SSL on, Cloudflare adds CAA records for its own CAs beside the declared ones, which
aren't in the dashboard or the API, so the plan can't report them. Off, the declared records are the whole policy;
check with `dig CAA troupe.run @audrey.ns.cloudflare.com` (spec: dns).

**The token.** A custom account API token with Zone → DNS → Edit, Zone → SSL and Certificates → Edit and Zone → Zone →
Read, on troupe.run only, no IP filter and no expiry. SSL and Certificates is there so a plan can read the Universal
SSL setting and an apply can change it; it also lets the token manage this zone's edge certificates, but not its SSL
mode or TLS versions (Zone Settings), and nothing beyond the zone (declare-universal-ssl design D3). It's in
1Password as `troupe-run-cloudflare-dns`, field `credential`, in vault `troupe.run`, and in CI's three environments as
`TF_VAR_cloudflare_api_token` (README). Check its scope without printing it:

```sh
export OP_ACCOUNT=l-a-u.1password.com
op run --env-file=tofu/secrets.env -- sh -c 'curl -s -H "Authorization: Bearer $TF_VAR_cloudflare_api_token" \
  https://api.cloudflare.com/client/v4/zones | python3 -c "import json,sys; print([z[\"name\"] for z in json.load(sys.stdin)[\"result\"]])"'
```

It should list `troupe.run` and nothing else. To rotate it, create the new token with the same permissions, replace the
1Password item's credential, run the README's environment-secret loop, then delete the old token in Cloudflare.

**The nameservers.** At Gandi, troupe.run's nameservers are `audrey.ns.cloudflare.com` and
`sterling.ns.cloudflare.com`. A plan warns when Cloudflare doesn't report the zone active, which is what changing them
causes. **Rollback:** set Gandi's three back (`ns-25-c.gandi.net`, `ns-61-b.gandi.net`, `ns-150-a.gandi.net`). Gandi's
LiveDNS zone still holds the original records, without the mail lockdown, the CAA policy or the Pages verification
record, so add those there first if the rollback is to keep them. No DS record is published, so there's no DNSSEC to
undo (#72).

**Pages.** Re-adding the site's custom domain reuses its existing certificate, so it can't force a new one. Org
Settings → Pages holds the org's verified domains, not the site's custom domain (that's in website's Settings →
Pages); removing a verified domain and adding it back changes its challenge value (#76).

**Checking the token another way.** `user/tokens/verify` returns 401 for this account-owned token: use
`accounts/<account id>/tokens/verify`, or the zone list above.

**The registration stays at Gandi.** Moving it to Cloudflare Registrar was declined (owner, 2026-10-19): it adds a
cost, and everything else is at Gandi. DNSSEC is parked in #72.
