# Proposal

## Why

`org-profile/.github/dco.yml`, delivered to `troupe-run/.github`, says `require: members: false`. The DCO App then
passes a member's signed, verified commit on a pull request without a `Signed-off-by` trailer. The merge queue
rebuilds each commit unsigned, and the App's merge-queue check asks every rebuilt commit for the trailer without
reading `members`. So a pull request can show DCO green and then fail in the queue, as troupe-run/troupe#328 did.
The owner decided (2026-12-05, #490) that DCO on the pull request should block a commit without a sign-off, so
nothing is queued without one.

## What Changes

- `org-profile/.github/dco.yml` requires the sign-off from members too: `require: members: true`, with a comment
  saying why. **This is what stops the merge queue failing on sign-off**: a commit without the trailer now fails DCO
  on the pull request, where it's cheap to fix, instead of passing there and failing in the queue.
- A test checks that `dco.yml` doesn't exempt members, so the exemption can't come back unnoticed.
- The guide's DCO section, corrected in #487, already says members sign off too because of the merge queue. Nothing
  in it changes: with this change the App enforces on the pull request what the guide already says.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `org-profile`: a new requirement that the DCO configuration exempts no one from the sign-off.

## Impact

- `org-profile/.github/dco.yml`: delivered to `troupe-run/.github` by the App once the owner approves the plan. The
  plan should show that one file changing there, and nothing else.
- `scripts/tests/test_org_profile.py`: a test of `dco.yml`.
- `openspec/specs/org-profile/spec.md`, at archive.
- troupe and infrastructure, which require `DCO`: a member's commit without the trailer fails DCO on the pull
  request. No open pull request in either has a commit without the trailer (checked 2026-12-06).
- website: unaffected. Its rules don't require `DCO` and the App posts no check on its pull requests (none on #187,
  #190 or #194's heads).
- Not a delivered guard file, so `guard_targets` aren't touched. Not touched: the files of infrastructure#488 and
  #491.
