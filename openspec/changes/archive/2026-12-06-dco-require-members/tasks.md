# Tasks

## 1. The DCO configuration

- [x] 1.1 Add a test to `scripts/tests/test_org_profile.py` that `org-profile/.github/dco.yml`'s `require.members` is
  `true`, and that its failure names the setting (design D2). Verify it fails against the current `members: false`.
- [x] 1.2 Set `require: members: true` in `org-profile/.github/dco.yml` with a comment saying why (design D1),
  keeping the source note on its first line. Verify the test from 1.1 passes and `uv run scripts/check.py` passes.
- [x] 1.3 Check the guide's DCO section (`org-profile/CONTRIBUTING.md`, from #487) agrees: it exempts no one and
  names the merge queue. Verify by reading it and by the #487 test passing.

## 2. Pull request

- [x] 2.1 Open a draft pull request that closes #490, and act on Claude's review until a pass leaves no must-fix or
  decision open. Verify `claude review completed` passes on the head. Verified on #493's head 31285d2, before the
  archive: the review found nothing, and `claude review completed` passed (run 47585772513).

## Workflow follow-up

- Archive the change on the branch before marking the pull request ready, so the plan the owner approves is of the
  final head.
- Once it's ready, check the plan shows only `.github/dco.yml` in `troupe-run/.github` changing, from the plan comment
  on the head.
- After the merge and the apply, check `troupe-run/.github`'s `.github/dco.yml` says `members: true`, and show that a
  member's pull request with a commit lacking the trailer fails DCO: on a throwaway `troupe-run/infra-probe-*`
  repository with the App, if the live check can't be shown safely (the owner's call). Then comment on #490 with the
  PR, the archived change and the probe.
