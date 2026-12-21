# Tasks

## 1. Close 0.7.0 and correct its description

- [x] 1.1 Record 0.7.0's corrected description, the owner's decision relayed by the orchestrator, word for word.
  Verify it reached this worker as the owner's (the task prompt says "owner decision, 2026-12-21").
  Done (owner, 2026-12-21, through the orchestrator): "Roles: config names people, the emails that are them and the
  roles they hold. A question, gate or escalation reaches whoever holds its role, and lineage records which person
  answered, in which role".
- [x] 1.2 In `tofu/milestones.json`, change the entry titled 0.7.0 (key `0.6.0`): its `state` from `open` to
  `closed`, and its `description` to 1.1's wording. Leave 0.8.0 (key `0.7.0`) as it is. Rename
  `test_today_s_release_in_progress_is_0_7_0` to `..._is_0_8_0`, asserting `0.8.0`. Verify `git diff` changes only
  those, and `uv run scripts/check.py` passes.
  Done: with 1.1's wording; see the commit's check.
- [x] 1.3 Check troupe-run/troupe#880 has merged and its install check is green. Verify
  `gh pr view 880 -R troupe-run/troupe --json state` reads `MERGED`, and the release install check's run for
  troupe-run-v0.7.0 succeeded.
  Done: troupe-run/troupe#880 merged 2026-12-21 09:24Z; release install check run 50769520124 (troupe-run-v0.7.0)
  succeeded.
- [x] 1.4 Check 0.7.0 is empty of open issues. Verify
  `gh issue list -R troupe-run/<repo> --milestone 0.7.0 --state open` lists nothing for troupe, infrastructure,
  website and claude-plugins. If one is still open, wait for it or ask the owner. Don't close the milestone over it.
  Done: 0 open in troupe, infrastructure, website and claude-plugins (2026-12-21).
- [x] 1.5 Open a draft pull request with `Closes #631`, using `--body-file`. Its body names the expected plan:
  `0 to add, 5 to change, 0 to destroy`. Act on Claude's review. Verify that the review of the last push completed
  with no must-fix or decision open. No local plan: CI's plan is the evidence (#261), checked on the final head under
  "Workflow follow-up".
  Done: #632. Claude's review of b99d2174 had no findings.
- [x] 1.6 Rebase this branch onto `origin/main` after its latest state commit. Verify
  `git rev-list --count HEAD..origin/main` is 0.
  Done: 0 behind; origin/main is still 8f5a0448.

## 2. Outcomes for the issues with no milestone

- [x] 2.1 Comment on #631 with the list of open issues with no milestone that were opened since 0.7.0 was scoped
  (`gh issue list -R troupe-run/<repo> --state open --search "no:milestone created:>=2026-12-18"`, troupe,
  infrastructure, website and claude-plugins). Group them, one line per issue, marking those that #607 already gave an
  outcome. Give each new one an outcome, through the orchestrator: into a milestone (which one), `parked` (with the
  reason to come back), or closed as not planned. Verify the comment is on #631.
  Done: issuecomment-7910692457 lists 15: 14 new and #631 itself, none on #607's record (counts corrected in
  issuecomment-7910706857).
- [x] 2.2 Carry out each outcome the owner gives, as the owner words it: set the milestone, add the `parked` label with
  a comment giving the reason, or run
  `gh issue close <n> -R troupe-run/<repo> --reason "not planned" --comment "<why>"`. Verify by re-running 2.1's query:
  it should list only issues the owner parked or kept open.
  Done: troupe#839 moved into 0.8.0. The query then lists the 13 the owner kept open as upkeep, and #631 (closed by
  this change's pull request).
- [x] 2.3 Record the outcomes on #631 in one comment: each issue, its outcome, and the owner's reason where given.
  Verify every issue from 2.1's list appears in it.
  Done: issuecomment-7910838943 (owner, 2026-12-21, through the orchestrator) accounts for all 14: 1 into 0.8.0, and
  13 upkeep. Nothing was parked or closed as not planned.

## Workflow follow-up

- Act on Claude's review of the last push, then archive the change on the branch by amending the last commit. Rebase
  onto `main`'s latest state commit before asking for the plan approval.
- Before the merge, check the plan on the final head's plan-pr run. It should read
  `0 to add, 5 to change, 0 to destroy`: milestone 0.7.0 (only `state` to `closed` and `description`), in each of
  troupe, infrastructure, website, `.github` and claude-plugins. Check that its list of issues with no milestone
  accounts for 2.3's record, together with #423's, #474's and #607's. Check that it leaves `.github` out, says why, and
  doesn't read "none". Post both on #631.
- When the plan of `main` runs, compare its list with those records. Before the owner approves the apply, any issue
  opened since then gets an outcome from the owner, added to #631's record.
- After the apply, check on GitHub (`gh api 'repos/troupe-run/<repo>/milestones?state=all'`) that:
  - milestone 0.7.0 is closed with the corrected description in all five repositories;
  - 0.7.0 still holds its closed issues;
  - the next drift check is green.
- Check that the merge dispatched a website Deploy run on `main`. Once it has finished, check that troupe.run/status/
  shows 0.7.0 under its released versions with its corrected description, and 0.8.0 as the release in progress.
- Check #631 is closed with a comment naming the pull request and the archived change, and that its card says Done.
