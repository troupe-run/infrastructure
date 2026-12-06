# Tasks

## 1. The guard's fixes name the URL form

- [ ] 1.1 Write failing tests first (`scripts/tests/test_guard_gh.py`): a refused
  `gh api -X POST repos/troupe-run/infrastructure/issues/501/dependencies/blocked_by -F issue_id=1` whose fix is
  `gh issue edit 501 -R troupe-run/infrastructure --add-blocked-by <blocker's issue URL>` and doesn't say to ask the
  owner or add to the list; the same for `DELETE .../dependencies/blocked_by/1` and `--remove-blocked-by`; a `GET` of
  the same endpoint still allowed; and `addBlockedBy`/`removeBlockedBy` mutation fixes naming the URL form. Verify they
  fail on main.
- [ ] 1.2 Add the two `GH_API_EQUIVALENTS` entries and widen the two `GH_MUTATION_EQUIVALENTS` texts (design D2).
  Verify the new tests pass, and that every template is still a command the guard allows (the existing test at
  `test_guard_gh.py` that collects `GH_API_EQUIVALENTS` templates).
- [ ] 1.3 Check that the allow-list didn't change: the URL form (add and remove) is still allowed and the REST write
  still refused, by a test for each against a live repository name.

## 2. The docs

- [ ] 2.1 Add "Linking issues" to `docs/development-workflow.md` (design D4): the URL-form command, add and remove; the
  `owner/repo#m` form refused; a pull request can't be a blocker, so link the issue it closes; anyone may run it
  (owner, 2026-12-06); the REST dependencies call isn't the route; the gh version probed. Verify the docs tests pass
  and that each command shown is one the guard allows (`guard.gh_decision`).
- [ ] 2.2 In the `gh-allow-list` row, name the dependencies endpoint beside the review-reply one as a refused write
  whose fix names its `gh` command. Verify `test_guard_docs.py` passes.
- [ ] 2.3 Add the cross-repository sentence to `org-profile/CONTRIBUTING.md`'s "How issues are related", linking to the
  new section by its full URL. Verify the org-profile tests pass.

## 3. Integration

- [ ] 3.1 Run `uv run scripts/check.py` and verify it passes.
- [ ] 3.2 Comment on #503 with the probe's results and the owner's decision, so the issue's diagnosis is corrected.
  Verify the comment is there.
