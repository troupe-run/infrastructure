# Tasks

## 1. Close 0.6.0 and redescribe 0.7.0

- [x] 1.1 Ask the owner (through the orchestrator) for 0.7.0's description, offering the draft in the proposal. Verify
  the answer is the owner's, relayed as `Owner decision (YYYY-MM-DD):`, and record it here word for word.
  Done (owner, 2026-12-18, through the orchestrator): "use the proposed wording for 0.7.0's description: Roles:
  config names people, the identities that are them (git email, OS login, TROUPE_ACTOR) and the roles they hold. A
  question, gate or escalation reaches whoever holds its role, and lineage records which person answered, in which
  role".
- [x] 1.2 In `tofu/milestones.json`, change the `state` of the entry titled 0.6.0 (key `0.5.0`) from `open` to
  `closed`, and set the `description` of the entry titled 0.7.0 (key `0.6.0`) to 1.1's wording. Rename
  `test_today_s_release_in_progress_is_0_6_0` to `..._is_0_7_0`, asserting `0.7.0`. Verify `git diff` changes only
  those, and `uv run scripts/check.py` passes.
  Done: with 1.1's wording; see the commit's check.
- [x] 1.3 Wait for troupe-run/troupe#837 to merge and its install check to be green, as the orchestrator reports.
  Verify `gh pr view 837 -R troupe-run/troupe --json state` reads `MERGED`.
  Done: troupe-run/troupe#837 merged 2026-12-18 03:54Z; release install check run 50220752618 succeeded.
- [x] 1.4 Check 0.6.0 is empty of open issues. Verify
  `gh issue list -R troupe-run/<repo> --milestone 0.6.0 --state open` lists nothing for troupe, infrastructure,
  website and claude-plugins. If one is still open, wait for it or ask the owner. Don't close the milestone over it.
  Done: 0 open in troupe, infrastructure, website and claude-plugins (2026-12-18). #607 itself had been put in
  0.6.0 by mistake (#474 had no milestone), and was taken out first.
- [x] 1.5 Open a draft pull request with `Closes #607`, using `--body-file`. Its body names the expected plan:
  `0 to add, 10 to change, 0 to destroy`. Act on Claude's review. Verify that the review of the last push completed
  with no must-fix or decision open. No local plan: CI's plan is the evidence (#261), checked on the final head under
  "Workflow follow-up".
  Done: #608. Claude's review of 1fa1ecf8 had no findings.
- [x] 1.6 Rebase this branch onto `origin/main` after its latest state commit. Verify
  `git rev-list --count HEAD..origin/main` is 0.
  Done: 0 behind; origin/main is still 2629fc15.

## 2. Outcomes for the issues with no milestone

- [x] 2.1 Comment on #607 with the list of open issues with no milestone that were opened since 0.6.0 was scoped
  (`gh issue list -R troupe-run/<repo> --state open --search "no:milestone created:>=2026-12-05"`, troupe,
  infrastructure, website and claude-plugins). Group them, one line per issue, marking those that #474 already gave an
  outcome. Give each new one an outcome, through the orchestrator: into a milestone (which one), `parked` (with the
  reason to come back), or closed as not planned. Verify the comment is on #607.
  Done: issuecomment-7832055341 lists 52: 5 with #474's outcomes still open, and 47 new.
- [x] 2.2 Carry out each outcome the owner gives, as the owner words it: set the milestone, add the `parked` label with
  a comment giving the reason, or run
  `gh issue close <n> -R troupe-run/<repo> --reason "not planned" --comment "<why>"`. Verify by re-running 2.1's query:
  it should list only issues the owner parked or kept open.
  Done: troupe#810 moved into 0.7.0 and troupe#707 into 0.19.0. The query then listed the 50 the owner kept open,
  and #607 (opened after the list was taken; closed by #608).
- [x] 2.3 Record the outcomes on #607 in one comment: each issue, its outcome, and the owner's reason where given.
  Verify every issue from 2.1's list appears in it.
  Done: issuecomment-7832058302 (owner, 2026-12-18, through the orchestrator) accounts for all 52: 5 keep #474's
  outcomes, 1 into 0.7.0, 1 into 0.19.0, and 45 new upkeep.

## Workflow follow-up

- Act on Claude's review of the last push, then archive the change on the branch by amending the last commit. Rebase
  onto `main`'s latest state commit before asking for the plan approval.
- Before the merge, check the plan on the final head's plan-pr run. It should read
  `0 to add, 10 to change, 0 to destroy`: milestones 0.6.0 (only `state` to `closed`) and 0.7.0 (only
  `description`), in each of troupe, infrastructure, website, `.github` and claude-plugins. Check that its list of
  issues with no milestone accounts for 2.3's record, together with #423's and #474's. Check that it leaves `.github`
  out, says why, and doesn't read "none". Post both on #607.
- When the plan of `main` runs, compare its list with those records. Before the owner approves the apply, any issue
  opened since then gets an outcome from the owner, added to #607's record.
- After the apply, check on GitHub (`gh api 'repos/troupe-run/<repo>/milestones?state=all'`) that:
  - milestone 0.6.0 is closed and 0.7.0 has the new description in all five repositories;
  - 0.6.0 still holds its closed issues;
  - the next drift check is green.
- Check that the merge dispatched a website Deploy run on `main`. Once it has finished, check that troupe.run/status/
  shows 0.6.0 under its released versions and 0.7.0's new description.
- Check #607 is closed with a comment naming the pull request and the archived change, and that its card says Done.
