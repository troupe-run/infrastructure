# Tasks

## 1. The guide's DCO section

- [x] 1.1 Add a test to `scripts/tests/test_org_profile.py` that the guide's "The DCO sign-off" section has no
  members' exemption, names the merge queue as the reason members sign off, and names `git commit -s` (design D2).
  Verify it fails against the current guide.
- [x] 1.2 Replace the section's last paragraph in `org-profile/CONTRIBUTING.md` with design D1's wording. Verify the
  test from 1.1 passes and `uv run scripts/check.py` passes.

## 2. dco.yml

- [x] 2.1 Report on #483 whether `org-profile/.github/dco.yml`'s `require: members: false` matters given the queue
  (design D3), and ask the owner whether to change it. Verify the comment is posted; leave `dco.yml` unchanged.

## 3. Pull request

- [x] 3.1 Open a draft pull request that closes #483, and act on Claude's review of the implementation. Verified on
  #487's head 9c7810e, before the archive: the review found nothing, and `claude review completed` passed (run
  47520757998).

## Workflow follow-up

- Archive the change on the branch before marking the pull request ready, so the plan the owner approves is of the
  final head.
- Before marking it ready, the review of the final head leaves no must-fix or decision open and
  `claude review completed` passes on it. That review can only run after the archive is pushed, so it's tracked here.
- Once it's ready, check the plan shows only `CONTRIBUTING.md` in `troupe-run/.github` changing, from the plan
  comment on the head.
- After the merge and the apply, check `troupe-run/.github`'s `CONTRIBUTING.md` has the new paragraph, and comment on
  #483 with the PR and the archived change.
