# Proposal

## Why

The org's contributing guide (`org-profile/CONTRIBUTING.md`, delivered to `troupe-run/.github`) says members of the
troupe-run organisation don't need the DCO sign-off on commits they author and sign cryptographically. That holds on
the pull request, but not in the merge queue: the queue rebuilds each commit unsigned, so DCO checks the trailer
there, fails the queue's commit, and the entry is dropped (troupe-run/troupe#328, 2026-11-11). The guide sent #328's
author and its review the wrong way, and two agent memories exist only to correct it (#483).

## What Changes

- **The DCO sign-off** loses the members' exemption. In its place: members' signed commits still need the sign-off
  where the repository asks for DCO, because the merge queue rebuilds each commit unsigned and DCO checks the
  trailer there.
- It says how to add the sign-off: `git commit -s`, or `git rebase --signoff main` for a branch, never by typing the
  trailer by hand. The website takes no sign-off.
- A test checks the guide's DCO section has no members' exemption and says members sign off too, with `git commit -s`.

`org-profile/.github/dco.yml` (`require: members: false`) is not changed here. Whether it should be is the owner's
decision, reported on #483 (design D3).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `org-profile`: a new requirement that the guide tells members to sign off too where DCO is required, and how.

## Impact

- `org-profile/CONTRIBUTING.md`: the last paragraph of "The DCO sign-off". Delivered to `troupe-run/.github` by the
  App once the owner approves the plan.
- `scripts/tests/test_org_profile.py`: a test of that section.
- `openspec/specs/org-profile/spec.md`, at archive.
- Not touched: `CLAUDE.md`, `README.md` and `docs/`, which infrastructure#480 is editing.
