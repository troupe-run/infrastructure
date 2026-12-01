# Design

## Context

See proposal.md for why. The rule (`scripts/auto_merge.py`, spec `auto-merge`, the 2026-11-20 `auto-merge` change's
design D1-D12) judges each open pull request through one fixed list of conditions, cheapest first, reading GitHub's API
and, for complexity, a blobless bare clone of the repository (D2). It never runs a pull request's code.

What a Dependabot pull request looks like, read on 2026-12-01 (troupe#579, infrastructure#440, website#168, #171, #55):
- GraphQL `author`: `{__typename: "Bot", login: "dependabot", databaseId: 49699333}`; REST `user`:
  `{login: "dependabot[bot]", id: 49699333, type: "Bot"}`.
- Each commit: REST `author` `dependabot[bot]` (id 49699333, `Bot`), `committer` `web-flow` (id 19864447), git
  committer `GitHub <noreply@github.com>`, `verification.verified: true`, and a message ending in
  `Signed-off-by: dependabot[bot] <support@github.com>` after a YAML block:
  ```
  updated-dependencies:
  - dependency-name: pydantic
    dependency-version: 2.14.4
    dependency-type: direct:production
    update-type: version-update:semver-patch
  ...
  ```
  Dependabot calls `@astrojs/starlight` 0.42.11 → 0.43.1 `semver-minor`, and typescript 6.0.3 → 7.0.2 `semver-major`.
- `pull_request` runs for the head: actor and triggering actor `dependabot[bot]`, and `troupe-run-dependabot[bot]`
  for the runs its body edit starts (the `dependabot-issues` workflow links the issue). That App has Issues, Pull
  requests and Dependabot alerts only (oob/README.md), so it can't push.
- Claude's review is skipped (`claude-review.yml`'s gate refuses bots' pull requests, claude-pr-review D2); its
  result records coverage `unknown`.
- No `groups` are configured in `.github/dependabot.yml` (generated from `tofu/dependabot.json`), so each pull request
  updates one dependency today; the design doesn't rely on that.

## Goals / Non-Goals

**Goals:**
- Dependabot's minor and patch updates qualify under every condition the owner kept, with nothing read from text a
  person could have written deciding the path or the update's size.
- Each new setting lives in `auto-merge.toml`, read strictly like the rest.

**Non-Goals:**
- Changing the review workflow or giving Dependabot runs secrets (owner chose the mechanical check, 2026-12-01).
- Actions updates: `.github/**` stays protected, and a workflow isn't a manifest.
- Judging what a lockfile resolves (registries, hashes, transitive bumps): that's left to the required checks, as the
  rule already leaves lockfiles out of the line count.
- #427's other two items (test-only size limit, narrower `scripts/**`).

## Decisions

### D1. The path is chosen from the author's account, once per pull request

`PullRequest.dependabot` is true only when GraphQL's author is a `Bot` whose `databaseId` is 49699333 (Dependabot's
account, a constant in the code: it's GitHub's, not a policy). The query adds `__typename` and `... on Bot {
databaseId }` to `author`. A login alone isn't enough: logins are reused across types, the id isn't.

`judge` and `judge_every` take the condition list from `conditions(pr)`: `CONDITIONS` as today, or
`DEPENDABOT_CONDITIONS`:

ready → queued once per head → required checks → conversations → **Dependabot's commits** → **started by Dependabot**
→ archived → closed issues → **dependency versions only** → **the update** → protected → size. The diff comes
before the update so an Actions bump is refused naming the workflow it changes.

No review condition on this path (owner, 2026-12-01). Release-please and every other bot stay on the usual path, where
`commits` refuses them, unchanged.

*Alternative:* a flag that skips individual conditions. Rejected: two explicit lists make each path's conditions
readable in one place and in the record.

### D2. Dependabot's commits

Each commit (REST `pulls/<n>/commits`) has: `author.id` 49699333 and `type` `Bot`; `committer.login` `web-flow` with id
19864447 (GitHub's committer for commits it makes and signs); `commit.verification.verified` true; and the
`Signed-off-by:` trailer every path needs. Anything missing or of the wrong type fails as unreadable. A person
editing Dependabot's branch in the web UI is the author of that commit, so it fails on the author; a push from a
clone isn't GitHub-signed, so it fails on verification.

### D3. Started by Dependabot

As `pushed_by_author` (auto-merge D12), but every run's `actor` and `triggering_actor` login must be in the config's
`dependabot.pushers` (`dependabot[bot]`, `troupe-run-dependabot[bot]`). REST run actors carry the `[bot]` suffix, so
they're compared as REST gives them. `@dependabot rebase` asked by the owner makes the owner the triggering actor of
nothing (Dependabot pushes), so it still qualifies; a re-run the owner starts makes the owner a triggering actor and
refuses that head, which is the conservative side.

### D4. The update's size, from the lockfiles

The named dependencies and Dependabot's `update-type` come from the `updated-dependencies` block of each commit's
message (Dependabot's own commits, so D2 has already verified who wrote it). It's read with a small strict parser of
that fixed shape (`- dependency-name:` then indented `key: value` lines, up to `...`), not a YAML library; a block
missing, malformed, or naming nothing fails as unreadable.

The versions come from the lockfiles, not the title or body: each changed lockfile is read at the merge base and at
the head (git data from the clone, D6), and the dependency's entry found (`uv.lock`: the one `[[package]]` with that
normalised name; `package-lock.json`: `packages["node_modules/<name>"]`). It must be found, once, in at least one
changed lockfile with a different version on each side, and the head's version must equal the metadata's
`dependency-version`. Two entries of one name in a `uv.lock` side, or none at all, fail as "can't be compared".

Versions compare by their leading dot-separated numbers (`6.0.12.20261113` → 6, 0, 12, 20261113); a version that
doesn't start with a number, or a pre-release suffix on either side, can't be compared and fails. The first number
differing is **major**; else the second **minor**; else **patch**. With 0.y.z read the same way, a y change is minor
and a z change patch, and 0 → 1 is major (owner, 2026-12-01). The result must be in the config's `dependabot.updates`
and agree with Dependabot's `update-type` (`version-update:semver-<kind>`); disagreement fails, naming both.

*Alternative:* trust `update-type` alone. Rejected: the task asks for the version numbers, and two independent reads
agreeing cost little.

### D5. Dependency versions only

Every changed file must match `dependabot.manifests` or `dependabot.lockfiles`. A removed, added or renamed manifest
fails. Each manifest is parsed at the merge base and the head, by its file name:
- `pyproject.toml` (tomllib): the dependency lists are `project.dependencies`, each list in
  `project.optional-dependencies` and each in `dependency-groups`. Each string entry is split into name, extras,
  specifier and marker (PEP 508's shape, by a regular expression; a `name @ url` entry has no specifier and fails).
  The lists must have the same length and order; entries may differ only in their specifier, only for a named
  dependency (names normalised as PEP 503), and the new specifier must contain only version-specifier characters.
  With those lists replaced by their name/extras/marker skeletons, the rest of the document must be equal.
- `package.json` (json): `dependencies`, `devDependencies`, `optionalDependencies` and `peerDependencies` must have
  the same keys; values may differ only for named dependencies, and the new value must be a version range (digits,
  `.`, `^`, `~`, `<`, `>`, `=`, `*`, `x`, `-`, `|`, spaces and pre-release letters; no `:`, `/` or `@`, which a URL,
  a path, a git source or an `npm:` alias needs). Everything else must be equal.

A manifest with any other name fails ("no parser"). The result is kept per file, so `protected` (next) can exempt a
manifest only if this condition proved it version-only, even when `judge_every` runs on after a failure.

### D6. Reading files at two revisions

`PullRequest` takes a `git` reader beside `measure`: `merge_base(pr)` and `show(pr, revision, path) -> bytes | None`.
`Clones` implements it with the clone it already fetches per pull request (`merge-base main <head>`, `git show`), so
lockfiles over the contents API's 1 MB limit read the same way and nothing new is called on GitHub. Tests pass a
reader backed by recorded files (`GitTape` records them beside the API reads in `judge --tape`; `ReplayGit`
answers from them). The clone and complexity code moves, unchanged, to `scripts/auto_merge_git.py`, which keeps
`auto_merge.py` under the size gate's 48 KiB limit; `auto_merge` re-exports what tests and callers used.

### D7. Protected, on the Dependabot path

`protected` runs unchanged except that a manifest D5 proved version-only isn't a hit for the protected entries that
are themselves manifest names (the root `pyproject.toml` and `package.json`). Any other entry that matches it
(`.github/**`, `scripts/**` in infrastructure), a delivered file and a deleted component still are (#448's review). In practice D5 already
refuses anything that isn't a manifest or lockfile, so this condition only matters for the root manifests.

### D8. `auto-merge.toml`'s `[dependabot]` table

```toml
[dependabot]
updates = ["minor", "patch"]               # owner, 2026-11-28 (#427) and 2026-12-01 (0.y = minor)
manifests = ["**/pyproject.toml", "**/package.json"]
lockfiles = ["**/uv.lock", "**/package-lock.json"]
pushers = ["dependabot[bot]", "troupe-run-dependabot[bot]"]
```

Required, every key required, unknown keys refused, `updates` only from `major`, `minor`, `patch`, as D4 of the
auto-merge design reads the rest. One table for all three repositories: nothing differs between them, and a
repository table that needed to differ would add the key then. The comments cite each owner decision, including that
the diff check replaces the review on this path (2026-12-01).

### D9. The record

The queued and dry-run comments say `under the safe-PR rule v1 (#319), on the Dependabot path`, and list the path's
conditions, so the owner can see why no review was needed. The run summary line is unchanged in shape.

## Risks / Trade-offs

- [Dependabot ships a malicious or broken release of a dependency] → the same exposure as merging it by hand
  unchanged, as the owner did for 12 in the dry-run week; the required checks still run, and Dependabot's cooldown
  (3 days for patches, 7 for minors) delays fresh releases.
- [A lockfile change beyond the named package, such as a transitive bump or a changed source] → not judged (non-goal);
  CI installs from it. Recorded so a later change can narrow it if it matters.
- [GitHub changes `web-flow` or Dependabot's ids or message shape] → every read is strict, so a change refuses (the
  pull request waits for the owner) rather than passing.
- [A leaked merge key] → can't make a commit GitHub signs as Dependabot's, so D2 refuses its pushes, as D12 does today.
- [0.y minors break more often] → the owner's choice (2026-12-01); CI is the gate.

## Migration Plan

Merge (the owner's: `auto-merge.toml` and `scripts/**` are protected). The next run judges the open Dependabot pull
requests on the new path. Rollback: revert the commit, or set `updates = []` to stop the path without a code change.
Before marking the pull request ready, its dry-run (`run --recorder --as-if dry-run`, from this branch) against the
open Dependabot pull requests is posted on it.
