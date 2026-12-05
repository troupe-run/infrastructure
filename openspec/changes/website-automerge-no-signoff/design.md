# Design

## Context

See proposal.md for why. Today `commits` (the person path) and `dependabot_commits` (the Dependabot path) in
`scripts/auto_merge.py` each refuse any commit whose message has no `Signed-off-by:` line, in every repository.
`required_checks`, an earlier condition on both paths, already reads `repos/troupe-run/<repo>/rules/branches/main` and
lists each required check's context and integration. Which repositories require `DCO` is declared once, in
`tofu/required-checks.json`, applied to the rulesets by the owner (spec: rulesets, "The required names SHALL be declared
in one place"); the org guide's sign-off table is checked against the same file (spec: org-profile).

## Goals / Non-Goals

**Goals:**
- A website commit with no sign-off passes the commits condition on both paths; a troupe or infrastructure one still
  fails it.
- Whether a repository needs a sign-off is decided in one place, the one GitHub enforces.

**Non-Goals:**
- Changing the guard's local sign-off rules, or the org guide (#483).
- Dropping the trailer check where DCO is required, though the required `DCO` check covers the same ground there: the
  owner kept it for troupe and infrastructure.

## Decisions

### D1. Decide from main's live rules, not a file or a new setting

A repository needs a sign-off when its `main` rules, as GitHub returns them, require a check whose context is `DCO`.

- **Alternative: a `sign_off` key per repository in `auto-merge.toml`.** Rejected: a second place to say the same
  thing, which can disagree with the rulesets. That disagreement is this bug: the website dropped DCO and auto-merge
  wasn't told.
- **Alternative: read `tofu/required-checks.json` from main's checkout.** Workable, and it's the file the rulesets are
  made from. Rejected because between a merge and its apply the file says one thing and GitHub enforces another, and
  it adds a second file auto-merge has to parse strictly. The live rules are what the required-checks condition already
  judges green, so the two conditions can't disagree, and drift between the file and the live rules is the drift
  check's job, not auto-merge's.
- **Match on the context only, not the DCO App's integration id (1861).** The rulesets name the App as well, but a
  required check called `DCO` from any source means the repository asks for sign-offs. Pinning the id would add a
  second constant to keep in step with `tofu/repositories.tf` for no gain.

### D2. Read the rules once per pull request

`PullRequest` gets a cached `required` property: the list of `(context, integration_id)` pairs `required_checks`
builds today, read and shape-checked the same way (`_list`, `_dict`, `_text`, so a bad shape raises
`AutoMergeError`). `required_checks` uses it, and a `sign_off` property (`"DCO"` among the contexts) serves both
commit conditions. The rules are read once per pull request, as now. A repository's rules are the same for every pull
request in a run, but caching per pull request keeps the change small and matches how the other reads work.

An unreadable answer raises in whichever condition reads it first. `required_checks` runs before both commit
conditions, so in practice it fails there, recorded as the verdict's error; the commit conditions never see a
"don't know" that they could take as "no sign-off needed".

### D3. Say what was judged

The commits check's `saw` names the case: "each a person's and signed off" where a sign-off is needed, and "each a
person's; website requires no sign-off" (the repository's name) where it isn't, so a dry-run or queued comment never
claims a sign-off that wasn't checked. The Dependabot path's text does the same.

## Risks / Trade-offs

- [DCO is dropped from troupe or infrastructure by mistake] → auto-merge then stops asking for sign-offs there. The
  change to `tofu/required-checks.json` is on infrastructure's protected list (`tofu/**`), so it can't auto-merge, and
  it needs the owner's plan approval to apply.
- [A required check named `DCO` that isn't the DCO App] → auto-merge asks for sign-offs, the stricter outcome.
- [Rules read once per pull request, not per repository] → the same number of reads as today; no new API load.

## Migration Plan

Merging is the deployment: `auto-merge.yml` runs main's copy of the script. Open website pull requests are judged on
the next run (every 15 minutes at most). Nothing is applied or delivered. Rollback is reverting the commit.
