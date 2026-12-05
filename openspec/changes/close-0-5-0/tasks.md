# Tasks

## 1. Close 0.5.0 and redescribe 0.6.0

- [x] 1.1 In `tofu/milestones.json`, change the `state` of the entry titled 0.5.0 (key `0.4.0`) from `open` to
  `closed`, and set the `description` of the entry titled 0.6.0 (key `0.5.0`) to "Cues: a run can pause and carry on.
  Tools a flow runs as steps and an agent can call (starting with wait), and questions with a structured brief, asked
  by an agent or a flow". Rename `test_today_s_release_in_progress_is_0_5_0` to `..._is_0_6_0`, asserting `0.6.0`.
  Verify `git diff` changes only those, and `uv run scripts/check.py` passes.
  Done: see the commit's check.
- [x] 1.2 Open a draft pull request with `Closes #474`, using `--body-file`, and act on Claude's review. Verify that the
  review of the last push completed with no must-fix or decision open. No local plan: CI's plan is the evidence
  (#261), checked on the final head under "Workflow follow-up".
  Done: #475. Claude's review of b505699 had no findings.
- [x] 1.3 Wait for troupe-run/troupe#642 to be done. Verify `gh issue view 642 -R troupe-run/troupe --json
  state,closedByPullRequestsReferences` shows it closed by a merged pull request (`gh pr view <n> -R troupe-run/troupe
  --json state` reads `MERGED`).
  Done: troupe-run/troupe#642 closed by troupe-run/troupe#645, merged 2026-12-05 05:59Z.
- [x] 1.4 Check 0.5.0 is empty of open issues. Verify
  `gh issue list -R troupe-run/<repo> --milestone 0.5.0 --state open` lists nothing for troupe, infrastructure and
  website. If one is still open, wait for it or ask the owner; don't close the milestone over it.
  Done: 0 open in troupe, infrastructure and website, after troupe#643 merged and closed troupe#644 (2026-12-05).
- [x] 1.5 Rebase this branch onto `origin/main` after its latest state commit. Verify
  `git rev-list --count HEAD..origin/main` is 0.
  Done: 0 behind; origin/main is still e8fc382.

## 2. Outcomes for the issues with no milestone

- [x] 2.1 Comment on #474 with the list of open issues with no milestone
  (`gh issue list -R troupe-run/<repo> --state open --search no:milestone`), grouped, one line per issue, marking
  those that #423 already gave an outcome. Ask the owner (through the orchestrator) for each new one's outcome: into a
  milestone (which), `parked` (with the reason to come back), or closed as not planned. Verify the comment is on #474.
  Done: issuecomment-7431820595 lists 86 (`.github` left out): 49 with #423's outcomes still open, 37 new, including #474.
- [x] 2.2 Carry out each outcome the owner gives, at their word: set the milestone, add the `parked` label with a
  comment giving the reason, or `gh issue close <n> -R troupe-run/<repo> --reason "not planned" --comment "<why>"`.
  Verify by re-running the 2.1 query: what it still lists is only issues the owner parked or kept open.
  Done: troupe#572, #588 and #589 moved into 0.6.0. The query then listed 83 (troupe 47, infrastructure 29, website 7), all kept open by the owner.
- [x] 2.3 Record the outcomes on #474 in one comment: each issue, its outcome, and the owner's reason where given.
  Verify every issue from 2.1's list appears in it.
  Done: issuecomment-7431847119 (owner, 2026-12-05, through the orchestrator) accounts for all 86: 49 keep #423's outcomes, 3 into 0.6.0, 33 new upkeep, #474 closed by the PR.

## Workflow follow-up

- Act on Claude's review of the last push, then archive the change on the branch. Rebase onto `main`'s latest
  state commit before asking for the plan approval.
- Before the merge, on the final head's plan-pr run, check the plan is `0 to add, 8 to change, 0 to destroy`:
  milestones 0.5.0 (only `state` to `closed`) and 0.6.0 (only `description`) in each of troupe, infrastructure,
  website and `.github`. Check that its list of issues with no milestone matches 2.3's record (or what the query lists
  then), leaves `.github` out saying why, and doesn't read "none". Post both on #474.
- When the plan of `main` runs, compare its list with 2.3's record. Any issue opened since then gets an outcome from
  the owner, added to #474's record, before the owner approves the apply.
- After the apply, check on GitHub that milestone 0.5.0 is closed and 0.6.0 has the new description in all four
  repositories (`gh api 'repos/troupe-run/<repo>/milestones?state=all'`), that 0.5.0 still holds its closed issues,
  and that the next drift check is green.
- Check that the merge dispatched a website Deploy run on `main`. Once it has finished, check that troupe.run/status/
  shows 0.5.0 under its released versions and 0.6.0's new description.
- Check #474 is closed with a comment naming the pull request and the archived change, and that its card says Done.
