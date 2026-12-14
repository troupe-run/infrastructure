# Tasks

## 1. Document the route

- [x] 1.1 Add "A probe pull request" to `docs/pull-requests.md` (design D1: the size gate), from the #556
  draft with the coordinator's corrections (design D1–D5), and verify every fact it states against troupe#782,
  troupe's `ci.yml` and the rule rows it names.
- [x] 1.2 Point the ready-once-clean paragraph in "Claude's review" to the new section, and verify the link's anchor
  resolves (`grep -n 'pull-requests.md#a-probe-pull-request' docs/development-workflow.md` and the heading).
- [x] 1.3 Write the owner's decision on who closes the probe and deletes its branch into the marked sentence, with
  its date, and verify no marker is left in the docs (`grep -n 'OWNER DECISION' docs/*.md` finds
  nothing). Done (owner, 2026-12-14): "only for a probe PR the owner opened, once its results are read, the worker
  closes it unmerged and deletes its branch (gh pr close, git push origin --delete). Every other PR close or branch
  delete stays with the owner." Written as that narrow exception, citing the decision (design D5).

## 2. Check

- [x] 2.1 `openspec validate document-probe-pr-route --strict` passes, and `uv run scripts/check.py` passes.

## Workflow follow-up

- Open a draft pull request that closes #559, act on Claude's review, mark it ready.
- Archive on the branch, then `openspec validate pull-requests --type spec --strict` and the full check.
