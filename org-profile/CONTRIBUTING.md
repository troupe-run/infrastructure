<!-- Source: troupe-run/infrastructure (org-profile/CONTRIBUTING.md). Change it there; this copy is written by the App. -->
# Contributing to troupe

Thanks for helping. This guide applies to every troupe-run repository. Setting up and running a repository is in
its README.

## Licence and sign-off

Contributions are accepted under the repository's licence. Some repositories also ask for a sign-off on each
commit:

| Repository | Licence | Sign-off |
|---|---|---|
| [troupe](https://github.com/troupe-run/troupe) | Apache-2.0 | DCO |
| [infrastructure](https://github.com/troupe-run/infrastructure) | Apache-2.0 | DCO |
| [website](https://github.com/troupe-run/website) | MIT for code, CC BY 4.0 for content | None: no DCO, no CLA |
| [claude-plugins](https://github.com/troupe-run/claude-plugins) | Apache-2.0 | DCO |
| [workspace](https://github.com/troupe-run/workspace) | Apache-2.0 | DCO |

You keep the copyright in your work. There's no separate agreement to sign.

The troupe name, logo, mark and characters are trademarks of HPS.GD PTY LTD and aren't covered by any of these
licences.

### The DCO sign-off

Where a repository asks for it, the sign-off is under the
[Developer Certificate of Origin](https://developercertificate.org/) (DCO). It's one line in each commit, which
`git commit -s` adds for you:

```
Signed-off-by: Your Name <you@example.com>
```

It certifies that you wrote the change, or otherwise have the right to submit it under the repository's licence.

Forgot it? `git commit --amend -s` fixes the last commit, and `git rebase --signoff main` fixes every commit on
your branch.

Members' signed commits still need the sign-off where the repository asks for DCO: the merge queue rebuilds each
commit unsigned, so DCO checks the trailer there. Add it with `git commit -s` (or `git rebase --signoff main`),
never by typing the trailer yourself. The website takes no sign-off.

## Questions

Ask them in [troupe's discussions](https://github.com/troupe-run/troupe/discussions/categories/q-a), not in an
issue, whichever repository they're about. An issue is for work: a feature, a bug or a decision.

## How work flows

troupe is built with [OpenSpec](https://github.com/Fission-AI/OpenSpec). GitHub holds what we want and its
status; OpenSpec holds what the system does and how each change will do it.

1. **An issue says what and why.** Use the Feature, Bug or Decision form. A Task or an Epic has no form: a
   maintainer sets its type. A Decision issue is an open question, with the research done: options, evidence and a
   recommendation.
2. **An OpenSpec change says how.** It lives under `openspec/changes/<name>/`, on a branch named `<name>`, with a
   proposal, spec deltas, a design and tasks. Its proposal cites the issue.
3. **A pull request delivers it.** It's opened as a draft, names the change and closes the issue (`Closes #12`).
   Specs, code and tests change together, and the repository's check passes before every commit (its README says how
   to run it).
4. **Claude's review is acted on.** It reviews each push, and posts every finding as a conversation on the lines
   it's about, labelled for who resolves it. A **must-fix** is fixed, or answered with a reason (a fix needs no
   reply, since the review sees the push; a reason is posted before any push), and the review resolves it on its
   next run once it's addressed. A **nit** is fixed, or answered (a follow-up issue, or why it
   isn't worth it), and the author resolves it, or the review does once a push has fixed it. A **decision** is the
   maintainer's, and so is a must-fix still in
   dispute after the re-review. The review runs again on each push, and on each reply to one of its
   open must-fixes, so a must-fix answered with a reply alone is judged when the reply is posted. A required check,
   `claude review completed`, holds the pull request until the review of its head has completed and read changed
   code it was given, measured from its tool calls; if the review was cancelled or failed, its run is re-run, and if
   its sessions didn't together read every changed source and test file in full, the pull request isn't reviewed
   yet. A large pull request's reading is split across sessions, and data such as fixtures is left to the tests
   that use it; prose it didn't read in full is named in a warning, and the check passes. Once the review of the last push
   leaves no must-fix or decision open, the change is archived (step 5), and once that push's review is clean too,
   the pull request is marked ready for review, so CI's full run,
   and the plan where there is one, test the code the review has finished with. The pull request can't merge while
   any conversation is open.
5. **Before the merge,** the change is archived on its branch, which updates `openspec/specs/`, so the pull
   request lands code, tests and specs together. The archive is amended into the last implementation commit, not
   a commit of its own, and a later fix is folded into the commit it belongs to. It's merged once every conversation is resolved, by rebase, through
   the repository's merge queue where it has one: the queue tests it on top of `main` and whatever is queued ahead of
   it, then lands what it tested.
6. **After the merge,** the issue gets a comment linking the PR and the change, and is closed.

Small fixes follow the same path. A bug fix adds the scenario that reproduces the bug to the spec.

[workspace](https://github.com/troupe-run/workspace) takes a plain pull request: it has no OpenSpec changes and no
Claude review, and its one required check is DCO.

Commit messages are [Conventional Commits](https://www.conventionalcommits.org/), for example `feat(cli): ...`,
`fix(docs): ...` or `ci: ...`.

## A fix from outside

A pull request made outside this workflow, for example in GitHub's editor, fails its `guard` check, because it isn't
on an OpenSpec change's branch. That's expected. A maintainer carries your fix through the workflow instead: they
put it on a change branch of their own, credit you as its co-author with a `Co-authored-by:` line, link your pull
request from theirs, and close yours when theirs merges. You don't need to do anything else.

## How issues are related

Work often grows while it's being done. Relate issues so that it still reads as one piece of work, whichever
repositories it's in. Each relationship answers one question:

- **Sub-issue of an Epic:** the parts of one outcome, in any repository. It answers "is the outcome done?" An issue
  with sub-issues is an Epic, and it's done when every sub-issue is.
- **Blocked by:** a real prerequisite, a Decision included. It answers "can this start?" A blocker in another repository
  is linked by its issue URL, and a pull request can't be a blocker: link the issue it closes ([linking
  issues](https://github.com/troupe-run/infrastructure/blob/main/docs/pull-requests.md#linking-issues)).
- **"Arose from" in the body:** where a follow-up came from, as a line such as
  `Arose from troupe-run/troupe#139.` The milestone rule below reads it.

Work found while doing a change becomes a sub-issue of the Epic its origin belongs to, so the Epic isn't done until
that work is, and it gets the "arose from" line too. When the origin has no Epic, or the follow-up isn't needed for
the outcome (it's parked, optional, or a new outcome of its own), it gets only the "arose from" line. Which of these a
follow-up is also decides its [milestone](#milestones).

Every issue has a type: Epic, Feature, Bug, Task or Decision.

## Milestones

Each milestone is a planned troupe release, and its description says what a user gets from it. Every repository
has the same milestones. When a milestone's last issue is closed, that version is released.

An issue goes in a milestone only if that release would wait for it: you can point to the part of the milestone's
description that needs it. Every other issue has no milestone, open or closed. So a milestone's open issues are what's
left before its release, and its closed ones are what it needed. When work was done is already recorded by its close
date, its pull request and the release notes.

- **A follow-up** takes the milestone of the work it [arose from](#how-issues-are-related) only when that work needs
  it: as a sub-issue of its Epic, or as an issue blocking it. An improvement that arose from the work gets the
  "arose from" line and no milestone.
- **Upkeep** has no milestone: development process, org upkeep, flaky tests outside an Epic a release needs, and
  dependency version bumps. A Dependabot security update's issue is the exception: it goes in the release in
  progress, so a release doesn't ship a vulnerability it could have fixed.
- **A Decision** goes in the milestone of the earliest work it blocks, and has none if it blocks nothing.
- **1.0.0** holds only the stability promise.

**When a milestone closes**, by a pull request setting its `state` to `closed` in `tofu/milestones.json`, every open
issue with no milestone is looked at, so none is forgotten. Each one gets an outcome: moved into a milestone because
it's now needed, labelled `parked` with a reason to come back, or closed as not planned. That pull request's plan
lists them.

Milestones may be renumbered, reordered or re-described as plans change. They're declared in
[`tofu/milestones.json`](https://github.com/troupe-run/infrastructure/blob/main/tofu/milestones.json), and
[troupe#139](https://github.com/troupe-run/troupe/issues/139) records why.

## Guardrails

Each repository that builds with this workflow enforces it with git hooks, Claude Code hooks and a GitHub check.
They refuse a shortcut with the rule's name and the fix. The rules, and how an override works, are in
[development-workflow.md](https://github.com/troupe-run/infrastructure/blob/main/docs/development-workflow.md).

## Before you open a pull request

Run the repository's checks. Each repository's README says how. A pull request needs every check to pass.

## Security

Please don't report security problems in public issues. See the [security policy](SECURITY.md).
