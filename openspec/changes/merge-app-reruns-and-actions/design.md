# Design

## Context

See proposal.md for why. The rule lives in `scripts/auto_merge.py` (the conditions, config and the protected check) and
`scripts/auto_merge_dependabot.py` (the Dependabot path). Two conditions read who started the head's `pull_request`
runs: `pushed_by_author` (a person's pull request; auto-merge design D12) and `started` (Dependabot's; dependabot-auto-
merge design D3). Both require every run's `actor` and `triggering_actor` to be an allowed account.

What GitHub records, read from the sweep's pull requests:

- rerun-capacity (`scripts/runner_capacity.py rerun`) calls `rerun-failed-jobs` with the workflow's `github.token`. The
  run keeps its `actor` (the pusher), gets `triggering_actor` = `github-actions[bot]`, and its `run_attempt` goes
  up. troupe#803: CI attempt 3; troupe#745, #735, #734 and infrastructure#583, #578, #549 the same.
- Dependabot's Actions updates (infrastructure#560, #561, #562, troupe#784, website#219, claude-plugins#9) change only
  lines of the form `uses: owner/repo@<40-hex sha> # vX.Y.Z`. Their commit metadata has `dependency-name: owner/repo`,
  `dependency-version: X.Y.Z` and an `update-type`. None touches a delivered workflow.
- The tags resolve to the pins: `actions/setup-node` v7.2.0 and `astral-sh/setup-uv` v10.4.2 are lightweight tags
  naming the pinned commit; `anthropics/claude-code-action` v1.0.296 is an annotated tag whose object is the pinned
  commit.

## Goals / Non-Goals

**Goals:**
- A re-run by the org's own automation never makes a head look pushed by someone else, on either path.
- Dependabot's minor and patch Actions updates qualify on the Dependabot path, proven from the diff, the versions and
  the pinned commits, never from the title or the comment alone.

**Non-Goals:**
- A person re-running a check (the owner clicking "Re-run") still refuses. The owner's decision names the org's
  automation, and a person's re-run is rare and visible.
- Runs whose `actor` is one of the org's Apps (the merge App's `auto-merged` label starts `mutation-pr` runs) still
  refuse. They only follow a queueing, which `not_queued_before` already refuses again; no sweep pull request was
  held by one.
- Composite actions (`.github/actions/**/action.yml`) and Docker `uses:` references. The config list can name more
  files later; the reader refuses a reference it can't read.
- Delivered workflows. Infrastructure delivers them, so their pins change at the source, and a delivered copy stays
  protected.

## Decisions

### D1. A re-run's triggering actor may be a listed re-runner

A run counts as started by its `actor` when `run_attempt` > 1 and `triggering_actor` is in a new top-level config list,
`rerunners = ["github-actions[bot]"]`. Its `actor` is still judged as before: the author off the path, a `pushers`
account on it. One helper, used by both conditions, returns each run's starters, so the two paths can't drift.

- Why the attempt: a first attempt's triggering actor is whoever caused the event. `github-actions[bot]` there would
  mean a workflow pushed or edited with the `GITHUB_TOKEN`, which is not a re-run. Only `run_attempt` > 1 is
  certainly a re-run of the same head and event.
- Why a config list, not a hard-coded name: the identity is the org's choice of token in rerun-capacity. If it moves
  to an App's token, the list changes with it, in the one named place (and an unknown or empty list is read strictly,
  like the other lists).
- Alternative: allow any re-run, whoever triggered it. Rejected: wider than the owner's decision.
- Alternative: drop `triggering_actor` and read `actor` only. Rejected: a first attempt's triggering actor is the real
  starter when someone reopens or edits the pull request.

### D2. Actions files are a Dependabot setting

`[dependabot] actions = [".github/workflows/*.yml", ".github/workflows/*.yaml"]`, matched as `protected` and
`manifests` are. `actions = []` turns Actions updates off without a code change, as `updates = []` turns the path off.
`versions_only_check` accepts a file that is a manifest, a lockfile, or an Actions file.

### D3. An Actions file may change only named actions' `uses:` pins

The file must be `modified`. Its base and head are read from the clone (as manifests are, via `pr.show`), split into
lines, and must have the same number of lines. Every line pair that differs must both match

    ^(?P<lead>\s*(?:-\s+)?uses:\s*)(?P<action>[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+)@(?P<ref>[^\s#]+)(?P<comment>\s+#.*)?$

with the same `lead` and the same `action`, and that action must be a name in the metadata. `uses:` pins are compared
line by line rather than by parsing YAML: a parsed comparison would drop the version comment D4 reads, and a line
comparison makes "anything else changed" exact, including comments and whitespace. A line Dependabot moves (it never
does) fails, as it should.

- Alternative: parse both versions with a YAML library and compare everything but `uses:`. Rejected: the comments matter,
  and a parse is less exact than the lines about what else changed.

### D4. An action's versions come from its pins

For each named action, each changed pin's version is read from the ref when it is a tag (`v7.2.0` or `7.2.0`), or from
the comment when the ref is a 40-hex SHA (`# v7.2.0`, the comment's first word, a leading `v` dropped). Anything else
(a branch, a SHA without a version comment) is unreadable. Every pin of the action must move between the same two
versions. Then, as `_judge` does for a lockfile: the new version must equal `dependency-version`, `update_kind(old, new)`
must equal the metadata's `update-type` when given, and the kind must be in `updates`. When the metadata has no
`update-type`, the kind from the versions decides alone.

An action named in the metadata may also appear in a lockfile or manifest only if it's a package too, which it never
is. So `_judge` reads an action's versions from its pins when its name has a `/` and no leading `@` and pins of it
changed, and otherwise as today.

### D5. A new SHA pin must be its tag's commit

For each distinct new (action, version, SHA): read `repos/<owner>/<repo>/git/ref/tags/<tag>`, where `<tag>` is the
comment's word as written (`v7.2.0`). If its object is a `tag`, read `git/tags/<sha>` once for the commit. The result
must equal the pin. A 404 or any other shape fails the condition, naming the action and tag. The reads go through the
same `GitHub` interface, so they're taped in fixtures and replayed in tests.

The comment is text Dependabot writes; this ties it to what will run. It costs one or two reads per action per
judgement, and an action repository is public, so the App's token reads it.

- Alternative: trust the comment, since every commit is Dependabot's and GitHub-signed. Rejected: the version decides
  minor against major, and the pin is what runs with the repository's secrets.

### D6. A proven Actions file is exempt from the default protected list only

`Rules` keeps the defaults' protected entries and the repository's own apart (today they're joined). In `protected`,
on the Dependabot path, an Actions file that D3 proved (kept on the pull request, like `manifests`) is a hit only for
an entry of the repository's own list or a delivered path. Today no repository's own list names a workflow, so
`.github/**` is the only entry it's exempt from; a future own entry protecting a workflow wins.

## Risks / Trade-offs

- [A malicious release under a minor tag] → The App now merges it unattended. The owner accepted this for packages on
  2026-11-28 and for Actions on 2026-12-16; every required check still runs on the new pin before queueing, and the
  `hold` label still stops it.
- [rerun-capacity's identity changes] → A run re-run under a new identity refuses again (safe), and the fix is a
  config line.
- [`github-actions[bot]` re-runs a run for a reason other than capacity] → It's still a re-run of the same head and
  event: it can't change what's merged, which is what the condition protects.
- [Dependabot changes how it writes pins] → The reader refuses what it can't read, so the pull request waits for the
  owner as it does today.

## Migration Plan

Merged by the owner (it changes `scripts/**` and `auto-merge.toml`). CI's plan shows no changes. The next auto-merge
run reads the new config and judges open pull requests by it; nothing else needs doing. To undo: set `actions = []`
and `rerunners = []`, or revert.
