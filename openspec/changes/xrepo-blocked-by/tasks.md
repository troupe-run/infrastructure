# Tasks

## 1. The guard's fixes name the URL form

- [x] 1.1 Write failing tests first (`scripts/tests/test_guard_gh.py`): a refused
  `gh api -X POST repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by -F issue_id=1` whose fix is
  `gh issue edit 501 -R troupe-run/infrastructure --add-blocked-by <issue URL>` and doesn't say to ask the
  owner or add to the list; the same for `DELETE .../dependencies/blocked_by/1` and `--remove-blocked-by`; a `GET` of
  the same endpoint still allowed; and `addBlockedBy`/`removeBlockedBy` mutation fixes naming the URL form. Verify they
  fail on main.
- [x] 1.2 Add the two `GH_API_EQUIVALENTS` entries and widen the two `GH_MUTATION_EQUIVALENTS` texts (design D2).
  Verify the new tests pass, and that every template is still a command the guard allows (the existing test at
  `test_guard_gh.py` that collects `GH_API_EQUIVALENTS` templates).
- [x] 1.3 Check that the allow-list didn't change: the URL form (add and remove) is still allowed and the REST write
  still refused, by a test for each against a live repository name.

## 2. The docs

- [x] 2.1 Add "Linking issues" to `docs/pull-requests.md` (design D4; the split in 2.4 put it there): the URL-form
  command, add and remove; the `owner/repo#m` form refused; a pull request can't be a blocker, so link the issue it
  closes; anyone may run it (owner, 2026-12-06); the REST dependencies call isn't the route; the gh version probed.
  Verify the docs tests pass and that each command shown is one the guard allows (`guard.gh_decision`).
- [x] 2.2 In the `gh-allow-list` row, name the dependencies endpoint beside the review-reply one as a refused write
  whose fix names its `gh` command. Verify `test_guard_docs.py` passes.
- [x] 2.3 Add the cross-repository sentence to `org-profile/CONTRIBUTING.md`'s "How issues are related", linking to the
  new section by its full URL. Verify the org-profile tests pass.

## 2b. The split (owner, 2026-12-06; design D4)

- [x] 2.4 Move "Working on a pull request", "The merge gates" and "Auto-merge" whole to a new `docs/pull-requests.md`,
  with "Linking issues" after the first, and leave a "Pull requests and merging" section of links in the workflow
  doc. Verify the moved text is byte-for-byte main's, apart from the cross-references the move needs (a diff against
  main's sections).
- [x] 2.5 Fix every live reference: cross-references both ways inside the two docs, `scripts/auto_merge_queue.py`,
  `scripts/quality_gates.py`, README, CLAUDE.md, the org guide. Verify no live file links to a moved anchor in
  development-workflow.md, and every relative link in both docs resolves to a heading.
- [x] 2.6 Lower the workflow doc's `[size.allow]` ceiling to its new size rounded up to the next KiB. Verify the size
  gate passes.

## 2c. The spec split (owner, 2026-12-07; design D5)

- [x] 2.7 Write the `pull-requests` delta: a Purpose and the nine requirements as ADDED, taken from the main spec and
  this change's linking requirement; and list the eight existing ones as REMOVED from `development-workflow`, each
  with its Reason and Migration. Verify `openspec validate xrepo-blocked-by --strict` passes.
- [x] 2.8 Point the citations at `pull-requests`: `scripts/guard.py`'s force-push section and `judge_force_push`, the
  headers of `test_guard_force_push.py` and `test_guard_blocked_by.py`, and the workflow doc's opening line. Verify no
  live file still cites `development-workflow` for the moved behaviour.
- [ ] 2.9 After the archive's sync, check each moved requirement is byte-identical to main's in `pull-requests`, and
  lower `development-workflow`'s `[size.allow]` ceiling to its new size rounded up to the next KiB. Verify the size
  gate passes.

## 3. Integration

- [x] 3.1 Run `uv run scripts/check.py` and verify it passes.
- [x] 3.2 Comment on #503 with the probe's results and the owner's decision, so the issue's diagnosis is corrected.
  Verify the comment is there.
