# Design

## Context

Two things decide what a pull request's files cost. Auto-merge's size check (`size()` in `scripts/auto_merge.py`)
leaves `generated` files out of the line and file counts, and `prose` and `tests` out of the line count, using the
globs in `auto-merge.toml`. Its complexity limits measure every changed file in the configured languages apart from
`complexity_exclude`, so code under `fixtures/` is measured there already. The review's plan step in
`.github/workflows/claude-review.yml` skips `REVIEW_SKIP` names, and sorts every other file into source and test,
prose or data with its `KINDS` list. Only source and test must be read for `claude review completed` to pass.

Each rule that goes wrong goes by a file's folder or name, not its kind (proposal.md, "Why"). Mapping every
exclusion found these:

| Where | Rule | What gets past |
| --- | --- | --- |
| auto-merge `generated` | `**/fixtures/**` | any code in a fixtures folder: lines and files (#649) |
| auto-merge `generated` | `**/uv.lock`, `**/package-lock.json` | any file with that name: lines and files |
| auto-merge `prose` | `openspec/**`, `docs/**` | any code there: lines (troupe's `openspec/.../split_tests.py`) |
| auto-merge `tests` | no limit | any number of test lines (#651) |
| review `REVIEW_SKIP` | basename anywhere | any file with that name is never read (#650) |
| review `KINDS` | `openspec` top directory | any code there is prose, so it can go unread |
| review `KINDS` | `LICENSE` name prefix | `LICENSE.py` is prose |
| review `KINDS` | suffixless under `fixtures/` | a script with no suffix is data |

Calibration over the last 191 merged pull requests in the four governed repositories (2026-12-24): none had non-data
lines under `fixtures/`, `docs/` or `openspec/`. Test lines per pull request: p50 3, p90 714, p95 1,273, max 5,552.
Of the 177 within the 800-line source cap, none had more than 1,600 test lines, and 2 had more than 1,200.

## Goals / Non-Goals

**Goals:**
- Every path-based exclusion takes out only a kind of file that isn't code. A new exclusion that doesn't name a kind is
  refused when the config is read.
- Every line a pull request changes counts toward some limit, or is a declared non-code kind.

**Non-Goals:**
- `complexity_exclude` (tests). Test code's complexity was never limited, and now the test line cap bounds its size.
- Prose by suffix anywhere (`.md`, `.txt`, `.svg`). That goes by kind already, which is the rule this change
  establishes.
- The Dependabot path's `lockfiles` list, which says which files Dependabot may change. It doesn't exclude anything.

## Decisions

All four were the owner's, on 2026-12-24, each option A of the question put to them with input and outcome examples.

### D1. Exclusions are typed globs, and the parser refuses an untyped one (Q1, #649)

`generated` becomes the data kinds in a fixtures folder: `**/fixtures/**/*.json`, `*.jsonl`, `*.ndjson`, `*.csv`,
`*.tsv`, `*.txt` and `*.md`. Fixture Markdown stays out of the file count, as it is today. `prose` becomes
`**/*.md`, `**/*.mdx` and `openspec/**/*.yaml`. `docs/` holds only Markdown in every repository, so `docs/**` adds
nothing. `parse_config` refuses a `generated` or `prose` glob unless its last segment either contains no wildcard (a
file name, such as `LICENSE`), or ends in a literal suffix after its last wildcard (`*.json`, `tsconfig*.json`). It
refuses `**`, `*`, `test_*` and `*.*`. The error names the key, the glob and the rule.

The `tests` list keeps its directory globs (`**/tests/**`). Everything in a test folder is test code, and its lines now
have their own cap (D2), so nothing there escapes.

*Alternatives:* drop `**/fixtures/**` and leave prose as it is. That counts fixture data, and code under `docs/` and
`openspec/` still escapes. Or count only known code suffixes. That misses `mutation_settings.py.fixture`, suffixless
scripts and every language not listed. A default-count rule fails stricter: a kind nobody named counts.

### D2. `max_test_lines = 1600` (Q2, #651)

A fifth limit in `LIMIT_KEYS`, in the defaults and overridable per repository like the others. `size()` compares the
test lines with it, and the summary reads `lines 120/800 (+1442/1600 test)`. This revisits #586 (owner, 2026-12-17:
"no cap"). The owner chose 1,600 over 1,200, because 1,600 would have held back none of the calibration's 177
pull requests, and 1,200 two.

### D3. A lock or state file is left out only beside its owner (Q3, #650)

The pairs are `uv.lock`: `pyproject.toml`, `package-lock.json`: `package.json`, `.terraform.lock.hcl`: `*.tf`, and
`terraform.tfstate`: `*.tf`. The owner is matched by name in the same folder. A file counts as beside its owner when
the owner is there at the commit the file is read from: the head for an added or changed file, the base for a deleted
one. So deleting a package's manifest and lock file together doesn't make the review read thousands of deleted lines.
Only a deleted lock file is judged at the base: one added or changed in a pull request that deletes its owner is read
and counted (coordinator, 2026-12-24).

- **Review:** `REVIEW_SKIP` becomes a dict from name to owner glob. The plan step lists the folder at the right
  revision with `git ls-tree --name-only -z <rev> -- <dir>/`, the merge commit `HEAD` or the base `HEAD^1`, and
  skips the file only on a match. Otherwise the file is listed like any other (`.lock`, `.hcl` and `.tfstate` aren't
  data kinds, so source and test).
- **Auto-merge:** `[defaults.lockfiles]` in `auto-merge.toml` holds the same pairs. The `generated` list loses its
  lock file globs. `size()` asks the pull request's git data whether the owner is beside the file. `GitData` gains
  `names(repository, revision, folder)`, which `Clones` answers with the same `ls-tree` on the bare clone (no blobs
  fetched). The answer is cached per folder and revision.
- **One declaration, tested:** the workflow can't read `auto-merge.toml`, since it runs in each repository from its
  own base. So the pairs are written in both places, and a test reads `REVIEW_SKIP` from the workflow and fails unless
  it equals `[defaults.lockfiles]`, as #603's test does for `RESTORED`.

Terraform's two files weren't excluded by auto-merge before. They are now, beside a `*.tf`, to keep one rule. Every
`tofu/` path is protected in infrastructure, so this changes no verdict there.

*Alternatives:* a fixed list of paths per repository, which would be kept by hand in two places. Or root only, which
breaks `tofu/`.

### D4. The review's kinds follow D1 (Q4)

In `KINDS`, `prose top directories` becomes `prose suffixes under openspec` (`.yaml`). Markdown is already prose
everywhere. `prose name prefixes` becomes `prose names` (`LICENSE`, `LICENSE.md`, `LICENSE.txt`), matched exactly.
`data directories, for files with no suffix` is removed, so a suffixless fixture is source and test. `named()` still
leaves out matches under `openspec/`, so a non-Markdown, non-YAML file there that's named only by its own change is
read too. `.txt` and `.svg` stay prose by suffix (Non-Goals).

The plan step's script is pinned by hash in `test_claude_review_workflow.py`, so the pin moves in the same commit.
`test_claude_review_generated.py`'s differential test is the check that nothing else moved: rerun against main's
step, the only paths whose kind changes are those this design names.

## Risks / Trade-offs

- [A pull request with more than 1,600 test lines now waits for the owner.] → In the calibration that's none of the
  177 within the source cap. The summary says which limit it hit, so the owner can queue it by hand.
- [A fixture of a kind not on the data list, such as `.toml` or `.patch`, now counts.] → troupe has four `.toml`
  fixtures and infrastructure a handful of small files. The calibration saw no such lines. A new data kind is added to
  `generated` by a pull request the owner merges, since `auto-merge.toml` is protected.
- [The review's lock file pairs and auto-merge's drift apart.] → The test in D3 fails on any difference.
- [The review's new reads of a misplaced lock file lengthen a run.] → Only when such a file exists, which is the case
  this change exists to read.

## Migration Plan

`auto-merge.toml` and `scripts/auto_merge*.py` are read from main at run time, so they take effect when the pull
request merges. `claude-review.yml` reaches troupe, website and claude-plugins through the delivery plan the owner
approves after the merge. Until a target's delivery is applied, its review keeps the old skip list and kinds. Rollback is reverting the commit, followed by the same delivery.
