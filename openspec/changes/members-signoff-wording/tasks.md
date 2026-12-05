# Tasks

## 1. The guide's DCO section

- [ ] 1.1 Add a test to `scripts/tests/test_org_profile.py` that the guide's "The DCO sign-off" section has no
  members' exemption, names the merge queue as the reason members sign off, and names `git commit -s` (design D2).
  Verify it fails against the current guide.
- [ ] 1.2 Replace the section's last paragraph in `org-profile/CONTRIBUTING.md` with design D1's wording. Verify the
  test from 1.1 passes and `uv run scripts/check.py` passes.

## 2. dco.yml

- [ ] 2.1 Report on #483 whether `org-profile/.github/dco.yml`'s `require: members: false` matters given the queue
  (design D3), and ask the owner whether to change it. Verify the comment is posted; leave `dco.yml` unchanged.

## 3. Pull request

- [ ] 3.1 Open a draft pull request that closes #483, and act on Claude's review until the review of the last push
  leaves no must-fix or decision open. Verify the `claude review completed` check passed on the head.
- [ ] 3.2 Mark it ready and check the plan shows only `CONTRIBUTING.md` in `troupe-run/.github` changing. Verify from
  the plan comment on the head.

## Workflow follow-up

- Archive the change on the branch before the merge.
- After the merge and the apply, check `troupe-run/.github`'s `CONTRIBUTING.md` has the new paragraph, and comment on
  #483 with the PR and the archived change.
