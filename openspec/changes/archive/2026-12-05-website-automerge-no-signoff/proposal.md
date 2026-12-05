# Proposal

## Why

Website pull requests no longer auto-merge (#481). The website takes no DCO sign-off: its ruleset doesn't require the
`DCO` check, and its contributions are accepted under its own licences (owner, 2026-10-16; spec: rulesets). Auto-merge
still requires a `Signed-off-by:` trailer on every commit "in every repository", and its spec has a scenario saying a
website commit without one isn't queued. Since the website stopped signing off, website#187 and #190 were merged by
hand. Earlier ones, such as website#176 and #178, were queued by the troupe-run-merge App.

The owner decided on 2026-12-05 that website commits don't need a sign-off to auto-merge, matching the no-sign-off
decision, and that troupe and infrastructure keep requiring it.

## What Changes

- **A sign-off is needed only where the repository requires DCO.** A pull request in a repository whose required
  checks include `DCO` still qualifies only when every commit it adds carries a `Signed-off-by:` trailer. In a
  repository whose required checks don't include it (today, website), a commit needs none.
- **What GitHub enforces is the one source.** Auto-merge already reads each repository's `main` rules from GitHub to
  judge its required checks. A repository needs a sign-off exactly when those rules require a check named `DCO`.
  Adding or dropping `DCO` for a repository (in `tofu/required-checks.json`, applied by the owner) changes what
  auto-merge asks for once it's applied, with no second setting to keep in step.
- **The same on the Dependabot path.** Dependabot's commits need a sign-off only where the repository requires DCO.
  Every other check of a Dependabot commit (its author, committer and GitHub's signature) is unchanged.
- **Rules that can't be read are an error.** If a repository's `main` rules can't be read, the pull request isn't
  queued and its verdict records the error, as the required-checks condition already does. It never falls back to
  "no sign-off needed".
- **What the commits check says it saw** names whether the repository needs a sign-off, so a dry-run comment on a
  website pull request doesn't claim its commits were signed off.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: "Every commit is signed off and the change is archived" becomes "Every commit is signed off where the
  repository requires DCO, and the change is archived", with scenarios for website, troupe, infrastructure and rules
  that can't be read. "On the Dependabot path every commit is Dependabot's and GitHub-signed" asks for a
  sign-off only where the repository requires DCO.

## Impact

- `scripts/auto_merge.py`: a pull request reads its repository's required checks once, for both the required-checks
  condition and the two commit conditions, which ask for a sign-off only where `DCO` is among them.
- Tests: `scripts/tests/test_auto_merge.py` and `test_auto_merge_dependabot.py`, with a case for each of troupe,
  infrastructure and website.
- Nothing is delivered and nothing changes in OpenTofu: `auto_merge.py` runs only in infrastructure, from main's
  checkout. The plan should show no changes.
- `docs/development-workflow.md`: one line of auto-merge's "What qualifies" list, which said every commit is signed
  off. It now says a sign-off is needed where the repository's main rules require DCO. Nothing else in `docs/`,
  `README.md` or `CLAUDE.md` changes, because #480 is editing them at the same time. (This proposal first said `docs/`
  didn't describe the condition. Claude's review of d5e4048 found this line, and the orchestrator agreed the edit.)
- Out of scope: the guard's own sign-off rules for commits, and the org guide's wording about signed commits (#483).
