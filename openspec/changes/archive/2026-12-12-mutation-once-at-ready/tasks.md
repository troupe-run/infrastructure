# Tasks

## 1. The report names its head, and the notice (`scripts/mutation_pr.py`)

- [x] 1.1 Write the tests first in `scripts/tests/test_mutation_pr.py`: the report carries `head` (version 2), and a
      report without one, with a malformed one, or at version 1 is refused naming it; the comment's second line is the
      hidden head line and it says "Measured at `<7>`"; `comment --current` adds the notice when the heads differ and
      not when they match; `mark` adds the notice, replaces an earlier one (one notice after two marks), takes it out
      when the head goes back, says "doesn't name the head" for a comment with no head line, and refuses a malformed
      head line or `--current`; `run --pr-head` writes the head to the report and the summary. Verify they fail on the
      unchanged script.
- [x] 1.2 Implement them (design D4, D5): `--pr-head` on `run`, `head` in the report and `load_pr_report`, the head
      lines in `comment`, `--current` on `comment`, and the `mark` command; update the module docstring's usage.
      Verify `uv run pytest scripts/tests/test_mutation_pr.py` passes, and mypy and ruff are clean.

## 2. The workflow (`.github/workflows/mutation-pr.yml`)

- [x] 2.1 Write the tests first in `scripts/tests/test_mutation_pr_workflow.py` (a new file: `test_mutation_workflows.py`
      would pass the 48 KiB size gate), and `test_mutation_workflows.py` for the merge's second parent: the triggers are `opened`,
      `synchronize`, `reopened`, `ready_for_review` and `labeled`; `mutate` runs only on `opened`, `ready_for_review`
      and `labeled` with `mutate`, never on a draft; the concurrency group gives `mark`, `mutate` and other labels
      their own groups (evaluated over each event); `unlabel` and `mark` hold pull requests write and no other
      permission, check out nothing or the base commit only, and use no secret; the mutate step passes the merge's
      second parent as `--pr-head`; the comment step's script, run with `gh` faked, reads the head before and after
      writing and edits again when it moved; the mark step's script edits the comment only when the body changed and
      does nothing without a comment; the unlabel step tolerates a 404. Verify they fail on the unchanged workflow.
- [x] 2.2 Change the workflow (design D1, D2, D3, D5, D6) and its header comment. Verify the workflow tests pass and
      `actionlint`/the check's workflow gates pass (`uv run scripts/check.py --scope mutation`, or the scope the
      check names for these tests).

## 3. The label (`tofu/labels/workflow.json`)

- [x] 3.1 Add `mutate` to `tofu/labels/workflow.json` with a colour and a description saying what it does. Verify the
      label tests and `tofu validate` pass, and that every managed repository's label set includes it (the labels
      tests over `repositories.tf`).

## 4. Docs

- [x] 4.1 Move the "Mutation testing" section of `docs/development-workflow.md` into a new `docs/mutation-testing.md`
      (owner decision, 2026-12-12: option C, since the updated paragraph took the file 233 bytes past its
      `[size.allow]` ceiling; part of #354). Leave a short "Mutation testing" section that links there, so links from
      other repositories still land. Update the links (`README.md`, `docs/pull-requests.md`), add the new doc to
      README's layout table, and lower the ceiling to the new size rounded up to the next KiB (84,992). In the new
      file, "On each ready pull request": once at ready, the head it names, the notice after later pushes, the
      `mutate` label, and that a re-run repeats the same head; README's row for the report likewise. Verify with
      `grep -rn "development-workflow.md#mutation" .` (no hit outside archived changes) and the full check's size
      gates. (Done: development-workflow.md 84,449 bytes, mutation-testing.md 15,634.)

## 5. Before ready

- [x] 5.1 Rebase onto the latest `main`, archive, and run the full check (`uv run scripts/check.py`), size gates
      included; validate strictly (`openspec validate mutation-once-at-ready --strict` before the archive, and
      `openspec validate mutation-testing --type spec --strict` and `labels` after). Verify all pass.
      (Done on 313fbc94, main at ecb0eaac: the change validated strictly, both main specs are valid after the
      archive, and the full check passed with every gate: 5,028 passed, 25 skipped; no added or grown file above
      49,152 bytes, mutation-testing/spec.md 41,114.)

## Workflow follow-up

- The plan, as evidence, once the pull request is marked ready (CI posts it, and it waits for the owner's approval):
  `mutate` created in each managed repository, and `mutation-pr.yml` and `mutation_pr.py` updated in troupe's
  delivery only (website and claude-plugins aren't listed, so unchanged). Nothing is pushed after the owner approves
  it.
- After the delivery: the next troupe pull request marked ready gets one run; a push after it shows the notice; adding
  `mutate` mutates the current head and the label comes off. Post the result on #553.
