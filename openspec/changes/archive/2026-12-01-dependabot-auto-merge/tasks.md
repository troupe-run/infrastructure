# Tasks

## 1. Fixtures from real pull requests

- [x] 1.1 Record tapes (`judge <repo> <n> --every --tape`) of troupe#579 (patch, package manifest), infrastructure#440 (patch, root `pyproject.toml`), website#168 (0.y minor, root `package.json`), website#55 (major) and infrastructure#432 (Actions), trimmed as provenance.json describes, with their manifests and lockfiles at the merge base and head (lockfiles trimmed to the named package's entries, and package-lock.json's root entry); add them to provenance.json
- [x] 1.2 Record a release-please pull request's tape (the newest closed one in troupe), for the "another bot" scenario

## 2. Config

- [x] 2.1 Tests first: the delivered `[dependabot]` table reads as minor+patch with the four globs and two pushers; a missing table, an unknown key, a wrong type and `updates = ["breaking"]` each fail naming the key; they fail before 2.2
- [x] 2.2 Parse `[dependabot]` strictly in `parse_config`; add it to `auto-merge.toml` with comments citing the owner decisions of 2026-11-28 (#427) and 2026-12-01 (0.y = minor; the diff check replaces the review on this path)

## 3. The path and its conditions

- [x] 3.1 Tests first, one per spec scenario of the Dependabot requirements, against the recorded shapes: the path chosen from the account id only (a person's look-alike and the release App stay off it); Dependabot's commits (a person's commit, an unverified one, a non-web-flow committer, no sign-off); started by Dependabot (an owner-started run fails); the update (patch, 0.y minor, 0 → 1, a major, metadata disagreeing, no metadata, a version that can't be compared, two uv.lock entries); dependency versions only (root manifest specifier passes; a tool setting, an added or removed dependency, a git URL, an Actions file, an unknown manifest name each fail); protected exempts only a proven manifest; the review isn't asked for on the path; see each fail. Done after 3.2-3.4, since the fixtures were recorded with the path's reads: instead of failing first, each was checked against 12 mutations of the implementation (verification, committer, starters, the protected exemption, update-type agreement, allowed types, path choice, account id, the kind's index, the rest-of-document check, named names, npm ranges), every one caught
- [x] 3.2 GraphQL author fields and `PullRequest.dependabot`; `conditions(pr)` and the two lists used by `judge` and `judge_every`
- [x] 3.3 `scripts/auto_merge_dependabot.py`: the commit, pusher, update and diff conditions, the metadata reader, the version comparison and the two manifest parsers; the size gate then moved the git and complexity code, unchanged, into `scripts/auto_merge_git.py`
- [x] 3.4 The git reader (`merge_base`, `show`) on `Clones`, passed to `PullRequest`; `protected` exempts proven manifests on the path
- [x] 3.5 The comment names the path (test on the comment body)
- [x] 3.6 A property test: for generated pairs of `pyproject.toml` dependency lists, the diff check passes exactly when only a named dependency's specifier changed (compared against a direct model of the rule)
- [x] 3.7 Every existing auto-merge test still passes (the usual path's behaviour is the same); the only edits to them give the two hand-built `Rules` the new `dependabot` field

## 4. Docs

- [x] 4.1 `docs/development-workflow.md`'s auto-merge section: what qualifies for Dependabot, what stays manual (majors, Actions, release-please, any other bot), and that the diff check stands in for the review there

## 5. Verify

- [x] 5.1 `uv run scripts/check.py` passes
- [x] 5.2 Dry-run from this branch against every open pull request (`run --recorder <file> --as-if dry-run`, owner's read-only login): each Dependabot pull request's verdict listed; the minor/patch package ones with green checks qualify, website#55 refused as major, the Actions ones refused, website#171 refused for its failing check. Posted on the pull request: https://github.com/troupe-run/infrastructure/pull/448#issuecomment-7304344671 (9 qualify; the four website minor/patch ones pass every Dependabot condition but fail `test`, as every website pull request does today)

## Workflow follow-up

- Draft pull request with `Closes #447`; act on the review; archive before ready.
- The owner merges it (`auto-merge.toml` and `scripts/**` are protected).
- After the merge, the next `auto-merge.yml` run queues the qualifying Dependabot pull requests; check #447 closed and Done, and comment on #427 that item 3 is done.
