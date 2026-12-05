# Design

## Context

"The DCO sign-off" in `org-profile/CONTRIBUTING.md` ends with the members' exemption. The rest of the section is
right: what the sign-off certifies, that `git commit -s` adds it, and how to fix a branch that lacks it. The table
above it already says which repositories take a sign-off, and a test ties it to `tofu/required-checks.json`.

The DCO App reads `org-profile/.github/dco.yml`, delivered to `troupe-run/.github`, which says `require: members:
false`. On a pull request, a member's commit that is signed and verified passes without the trailer (the App's
`lib/dco.js`: an exempt author's commit is skipped only when `commit.verification.verified`). In the merge queue
GitHub rebuilds each commit, unsigned (`%G?` is `N`). The App checks each rebuilt commit only for a `Signed-off-by`
trailer, whoever wrote it and whatever `members` says (`inspectMergeGroup` in its `index.js`), and fails the queue's
commit with "The merge queue built this commit without a Signed-off-by trailer"; its "Set DCO to pass" override isn't
offered there (troupe-run/troupe#328).

## Goals / Non-Goals

**Goals:** the guide matches what passes the merge queue, and says how to add the trailer.

**Non-Goals:** changing `dco.yml` (D3); editing `CLAUDE.md`, `README.md` or `docs/` (infrastructure#480 owns them).

## Decisions

### D1. Replace the exemption paragraph, keep the rest

The new last paragraph of the section:

> Members' signed commits still need the sign-off where the repository asks for DCO: the merge queue rebuilds each
> commit unsigned, so DCO checks the trailer there. Add it with `git commit -s` (or `git rebase --signoff main`),
> never by typing the trailer yourself. The website takes no sign-off.

"Never by typing the trailer" is because `git commit -s` takes the name and address from git's own settings, the
same ones the commit is authored with; a typed one can name the wrong person or put a private address in a public
history. The ownership sentence ("Their work already belongs to …") goes with the exemption it justified.

Alternative: drop the paragraph and rely on "Where a repository asks for it". Rejected: a member who knows the App's
`members: false` setting would still assume the exemption, as #328 did.

### D2. A test of the section's text

A test reads the guide's "The DCO sign-off" section and checks that it doesn't say members don't need the sign-off,
that it names the merge queue as the reason, and that it names `git commit -s`. It's a text check, like the existing
Questions test: what it falsifies is the exemption coming back, which is how #328 went wrong.

### D3. `dco.yml` is reported, not changed

`require: members: false` doesn't make the queue pass: the App's merge-queue check asks every rebuilt commit for a
trailer and doesn't read the setting. What it does is let a member's pull request show DCO green without sign-offs,
so the missing trailer is found only when the queue drops the entry. Setting `members: true` (or removing the
setting, whose default in the App is true) would fail DCO on the pull request instead, where it's cheap to fix, and
match the guide. That's a change to what the App enforces, so it was the owner's call. The owner chose it
(2026-12-05): DCO on a pull request should block a commit without a sign-off, so nothing is queued without one. It's
#490, a change of its own after this one.

## Risks / Trade-offs

- [Until #490 lands, the App's `dco.yml` still exempts members on the PR, so the guide is stricter than the PR's
  check] → that's deliberate: the guide describes what gets a pull request merged, and #490 closes the gap (D3).
