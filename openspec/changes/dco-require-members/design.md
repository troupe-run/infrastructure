# Design

## Context

The DCO App (dcoapp/app) reads `.github/dco.yml` from a repository, falling back to the org's `.github` repository.
troupe, infrastructure and website have no `dco.yml` of their own (checked 2026-12-06), so the org's copy, written
from `org-profile/.github/dco.yml`, is the one that applies. On a pull request the App skips a commit's trailer when
`require.members` is false, the author is a member, and the commit is verified (its `lib/dco.js`). In the merge
queue it checks every rebuilt commit for the trailer and doesn't read the setting (`inspectMergeGroup` in its
`index.js`; infrastructure#483's worker comment). The App's default for `require.members` is true.

The guide's DCO section, corrected in #487, already says members' signed commits still need the sign-off because the
queue rebuilds them unsigned, and a test keeps it saying so.

## Goals / Non-Goals

**Goals:** DCO on the pull request fails a commit without a sign-off, whoever wrote it; the setting can't quietly
return to an exemption.

**Non-Goals:** changing the guide (it already agrees); which repositories require `DCO` (`tofu/required-checks.json`);
`CLAUDE.md`, `README.md` or `docs/`; the files of infrastructure#488 and #491.

## Decisions

### D1. Say `members: true`, don't delete the block

Keep the file and set `require: members: true`, with a comment saying why: the queue rebuilds commits unsigned and
checks every trailer, so the pull request must too (#490).

Alternative: delete the `require` block, or the file, and rely on the App's default. Rejected: the reason would live
only in the App's source, a change to its default would change what we enforce without a plan, and deleting the file
would remove it from `troupe-run/.github`, a bigger plan than one file's content. An explicit setting is one named
place for the decision.

### D2. A test of the setting

`scripts/tests/test_org_profile.py` parses `org-profile/.github/dco.yml` and fails, naming `require.members`, unless
it is `true`. A missing key would also pass the App (its default), but the test asks for the explicit value D1
chose, so the file can't drift back to relying on the default either. It sits beside the guide's DCO test from #487,
so the two halves of the rule (what the guide says, what the App enforces) are checked together.

### D3. Website needs nothing

website's rules don't require `DCO` and the App posts no check on its pull requests, so the setting can't affect
what merges there. If the App were later added to website, its check would show but not block, and the guide says
website takes no sign-off; making website require DCO would be its own change to `required-checks.json`.

## Risks / Trade-offs

- [An open pull request whose commits lack the trailer turns red on its next DCO run] → none open in troupe or
  infrastructure on 2026-12-06; any later one is fixed with `git rebase --signoff origin/main`, which the guide and
  the workflow doc already give.
- [The App changes how it reads `members`] → the test pins our file, not the App; the post-apply probe shows the live
  behaviour once.

## Migration Plan

The plan for this pull request shows `.github/dco.yml` in `troupe-run/.github` changing and nothing else. The owner
approves it; CI applies `main`. Rollback is a pull request setting `members: false` again.
