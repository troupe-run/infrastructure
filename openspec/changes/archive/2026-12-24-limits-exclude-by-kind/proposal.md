# Proposal

## Why

Auto-merge's size limits and Claude's review both leave some files out: the size count skips generated files, prose
and tests, and the review skips lock files and doesn't have to read prose. Most of these rules go by a file's directory
or name, without asking what kind of file it is, so code can escape them. Code under `fixtures/`, `docs/` or
`openspec/` counts toward neither of auto-merge's size limits (#649). A file named like a lock file goes unread by the
review in any directory (#650). Test lines have no cap at all (#651). Mapping the class turned up more of the same:
three troupe `.py` files under `openspec/changes/archive/` that the review counts as prose, and so may leave unread.
They count toward no limit either. All four were found by #603's work.

## What Changes

- **Auto-merge exclusions name a file's kind.** `generated` and `prose` in `auto-merge.toml` become typed globs. A
  fixtures directory takes out only its data (`.json`, `.jsonl`, `.ndjson`, `.csv`, `.tsv`, `.txt`, `.md`), and prose
  is Markdown and `openspec/`'s YAML. Code anywhere counts. The config parser refuses an exclusion glob whose last
  segment names no suffix or file name (`dir/**`, `*`, `test_*`), so a bare directory exclusion can't come back.
- **Test lines get their own cap.** A new `max_test_lines = 1600` limits the lines of test files, which still don't
  count toward `max_lines`. **BREAKING** for the safe-PR rule's behaviour: a pull request with more than 1,600 test
  lines now waits for the owner. This revisits #586's "no cap" (owner, 2026-12-17). None of the last 177 merged pull
  requests within the source cap would have waited.
- **A lock or state file is left out only beside its owner.** `uv.lock` beside a `pyproject.toml`,
  `package-lock.json` beside a `package.json`, and `.terraform.lock.hcl` or `terraform.tfstate` beside a `*.tf` file.
  This applies both in the review's skip list and in auto-merge's exclusions. Anywhere else, the file is read and
  counted. A test holds the two declarations, the workflow's and `auto-merge.toml`'s, to the same pairs.
- **The review's kinds follow the same rule.** Under `openspec/`, only `.md` and `.yaml` files are prose. Licence
  files are `LICENSE`, `LICENSE.md` and `LICENSE.txt`, not every name starting with `LICENSE`. A suffixless file under
  `fixtures/` is source and test, not data.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `auto-merge`: generated files and prose are excluded by kind, not by directory; test lines have a 1,600-line limit;
  a lock file is excluded only beside its owner; the config refuses an untyped exclusion glob.
- `pr-review`: the skip list applies to a lock or state file only beside its owner; under `openspec/`, only Markdown
  and YAML are prose; licence files are named exactly; a suffixless file in a `fixtures/` folder is source and test.

## Impact

- `auto-merge.toml`, `scripts/auto_merge.py`, `scripts/auto_merge_config.py`, `scripts/auto_merge_git.py` and their
  tests. `auto-merge.toml` is protected, so the owner queues this pull request.
- `.github/workflows/claude-review.yml`'s plan step and the hash that pins it in `test_claude_review_workflow.py`.
  The workflow is delivered (`guard_targets`): its new copy reaches **troupe, website and claude-plugins** through a
  delivery plan the owner approves.
- `docs/pull-requests.md` and the review section of `docs/development-workflow.md`.
- Closes #649, #650 and #651.
