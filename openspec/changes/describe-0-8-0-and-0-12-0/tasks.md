# Tasks

## 1. The descriptions

- [ ] 1.1 Record the two descriptions, the owner's wording in #635's body (owner, 2026-12-22, through the
  orchestrator), word for word. Verify the text set in 1.2 matches #635's body character for character
  (`gh issue view 635 -R troupe-run/infrastructure --json body`).
- [ ] 1.2 In `tofu/milestones.json`, set the `description` of the entry titled 0.8.0 (key `0.7.0`) and of the entry
  titled 0.12.0 (key `0.11.0`) to 1.1's wording. Verify `git diff` changes only those two lines, and
  `uv run scripts/check.py` passes (`scripts/tests/test_milestones.py` included).
- [ ] 1.3 Check nothing else pins the old text. Verify
  `git grep -n "flows fork into tasks\|part of a flow repeats" origin/main` finds only `tofu/milestones.json` and
  archived changes, in infrastructure, troupe, website and claude-plugins.
- [ ] 1.4 Open a draft pull request with `Closes #635`, using `--body-file`. Its body names the expected plan:
  `0 to add, 10 to change, 0 to destroy`, milestones 0.8.0 and 0.12.0, `description` only, in each of troupe,
  infrastructure, website, `.github` and claude-plugins. Act on Claude's review. Verify the review of the last push
  completed with no must-fix or decision open. No local plan: CI's plan is the evidence (#261), checked on the final
  head under "Workflow follow-up".

## Workflow follow-up

- Archive the change on the branch by amending the last commit once the review is clean. Rebase onto `main`'s latest
  state commit before asking for the plan approval.
- Before the merge, check the plan on the final head's plan-pr run. It should read
  `0 to add, 10 to change, 0 to destroy`: milestones 0.8.0 and 0.12.0, only `description`, in each of the five
  repositories.
- After the apply, check on GitHub (`gh api 'repos/troupe-run/<repo>/milestones?state=all'`) that 0.8.0 and 0.12.0
  carry the new descriptions in all five repositories, and that the next drift check is green.
- Check that the merge dispatched a website Deploy run on `main`. Once it has finished, check that
  troupe.run/status/ shows both new descriptions.
- Check #635 is closed with a comment naming the pull request and the archived change, and that its card says Done.
