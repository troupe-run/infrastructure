# Tasks

## 1. Fixtures from the sweep

- [x] 1.1 Record troupe#734 (CI re-run by `github-actions[bot]`, attempt 2; the one sweep pull request held by the
  re-run alone), infrastructure#561 (Actions minor) and
  infrastructure#562 (Actions patch, annotated tag) with `uv run scripts/auto_merge.py judge <repo> <n> --every --tape
  <file>` as the owner's read-only login, trimmed as the earlier fixtures are; add the tag reads D5 needs; record
  each in `provenance.json`. Verify: each file loads in a `Replay`, and `provenance.json` names how it was made.

## 2. Re-runs by the org's own re-runners (#585; design D1)

- [x] 2.1 Add `rerunners` to `auto-merge.toml` and its strict reader in `auto_merge.py`, and verify with config tests:
  the delivered config reads `["github-actions[bot]"]`, a missing or mistyped `rerunners` fails naming the key.
- [x] 2.2 One helper for a run's starters, used by `pushed_by_author` and the Dependabot path's `started`; verify with
  tests named for what they check: troupe#734 as recorded is queued (re-run by rerun-capacity); a run whose actor is
  someone else isn't, whoever re-ran it; a first attempt triggered by `github-actions[bot]` isn't; a re-run by a
  person isn't; the Dependabot path takes a re-run alike. Each refusing test passes on main's code before the change
  too (it must stay refused).

## 3. Actions updates on the Dependabot path (#588; design D2-D6)

- [x] 3.1 Add `[dependabot] actions` to `auto-merge.toml` and its reader; verify with config tests (delivered globs,
  `actions = []` turns Actions off, a wrong type fails naming the key).
- [x] 3.2 The pins-only reader of an Actions file (D3) and `versions_only_check` accepting it; verify with tests: #561
  holds; a changed `run:`/`with:` line or a trigger fails naming the file and line; a changed action fails; an added,
  removed or renamed workflow fails; a `.github/dependabot.yml` change fails.
- [x] 3.3 An action's versions from its pins in the update condition (D4); verify: #561 is minor, #562 patch, a major
  derived from #561 fails naming the action and the major, pins that disagree fail, a pin with no readable version
  fails, metadata that disagrees with the pins fails.
- [x] 3.4 The tag check of new SHA pins (D5); verify: #561's lightweight and #562's annotated tag pass from the tape,
  a tag naming another commit fails naming the pin and the tag's commit, a missing tag fails.
- [x] 3.5 The protected exemption for a proven Actions file (D6), with `Rules` keeping its own entries apart; verify:
  #561 and #562 judged whole are queued; a delivered workflow still hits; a repository's own entry still hits; a
  person's pin-only change still hits `.github/**`.

## 4. Docs, config notes and the whole check

- [x] 4.1 Update `auto-merge.toml`'s Dependabot note ("Actions stay manual"), `docs/pull-requests.md` (the safe-PR
  rule: the author's push and Dependabot's updates) and `docs/development-workflow.md` where it names either rule;
  verify with `grep -rn "Actions stay manual\|Actions bumps" docs auto-merge.toml` showing no stale line.
- [x] 4.2 Run `uv run scripts/check.py` in full (slot through the coordinator), size gates included; verify it passes,
  and `openspec validate merge-app-reruns-and-actions --strict` passes.
- [x] 4.3 The plan: the PR body names the expected plan, "no changes" (only `scripts/`, `auto-merge.toml`, docs and
  OpenSpec change); verify against CI's posted plan. Done: the owner's local plan (`uv run scripts/tofu.py plan`) on
  f63c04fa, 2026-12-17 11:38: "No changes. Your infrastructure matches the configuration." (An earlier plan on
  7ec3e2db showed 6 changes, the delivered dependabot-dispatch.yml and rerun-capacity.yml from #590, because the
  branch predated it; rebased onto 7fbf12e3.) The split in 4.4 changes only specs, docs, comments and docstrings.
- [x] 4.4 Move the Dependabot path's requirements to a new `auto-merge-dependabot` capability (design D7), and point
  every citation of them there; verify: the synced `auto-merge` main spec is under 49,152 bytes, both main specs pass
  `openspec validate <spec> --type spec --strict`, the eight unedited requirements are byte-identical to their
  `auto-merge` text, and `grep -rn "spec: auto-merge[;,]" scripts auto-merge.toml` names no Dependabot-path file.

## Workflow follow-up

- After Claude's review of the last push is clean: archive into the last implementation commit, lease-push, run
  `openspec validate auto-merge --type spec --strict`, mark ready, and send ready-to-queue to the coordinator.
- After the merge: check #585 and #588 closed and their cards Done.
