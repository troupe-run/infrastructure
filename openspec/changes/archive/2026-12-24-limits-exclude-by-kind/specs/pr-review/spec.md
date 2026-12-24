# Spec Delta

## MODIFIED Requirements

### Requirement: The changed files and their diffs are listed before the review starts
Before Claude starts, a review run SHALL write each changed file's diff into the workspace, made from the checked-out
commit, and a list of what must be read: an added file whole; a modified or renamed file whole, as it is now, and its
diff; a deleted file's diff. A path the review's action restores from the base SHALL be read as its copy of the pull
request's version. Each target SHALL list the Reads that cover it. Binary files and a declared skip list need nothing.

#### Scenario: A large pull request
- **WHEN** a pull request adds 9,000 lines across 114 files
- **THEN** each of its changed text files has its whole diff in the workspace, none cut short, and the list names
  each file and diff to read

#### Scenario: A modified file
- **WHEN** a pull request changes one function in a 600-line module
- **THEN** the list names the whole module and its diff

#### Scenario: A pull request that grows CLAUDE.md
- **WHEN** a pull request adds two lines to `CLAUDE.md`, which the action puts back from the base before Claude starts
- **THEN** the list names the action's copy of the pull request's `CLAUDE.md` and counts the pull request's lines

#### Scenario: A long file
- **WHEN** a pull request adds a 60 KB file
- **THEN** its target lists consecutive Reads that cover every line, each small enough that Read returns it whole

#### Scenario: A deleted file
- **WHEN** a pull request deletes a module
- **THEN** the list names its diff, which holds every line that was removed

#### Scenario: A lockfile
- **WHEN** a pull request changes `uv.lock`, beside the `pyproject.toml` that owns it
- **THEN** the list needs nothing read for it, and says it's on the skip list

#### Scenario: Attributes that mark code binary
- **WHEN** a pull request adds a `.gitattributes` with `*.py -diff` and changes a `.py` file
- **THEN** that file's targets are listed as for any text file

#### Scenario: The diff can't be made
- **WHEN** the diff can't be made from the checkout
- **THEN** the run fails before Claude starts, saying so

### Requirement: One declared list decides which changed files are source and test
Before any session starts, the plan step SHALL sort each listed file with a line to read into source and test, prose
or data, from one declared list. Prose is Markdown, plain text, SVG, `LICENSE`, `LICENSE.md`, `LICENSE.txt` and YAML
under `openspec/`. Data is JSON and recorded streams and tables, except declared configuration. Every other file
counts as source and test, whatever its kind or folder. The run's summary SHALL show each file's kind.

#### Scenario: A module and its tests
- **WHEN** a pull request changes `src/troupe_runner_ollama/conversation.py` and `tests/test_ollama_conversation.py`
- **THEN** both count as source and test

#### Scenario: Fixtures and recorded streams
- **WHEN** a pull request changes `fixtures/ollama/thinking/events.json` and a `.jsonl` recording elsewhere, and test
  code names each of them or its folder
- **THEN** each is data

#### Scenario: A fixture with no suffix
- **WHEN** a pull request changes `fixtures/claude/stream-error`, a file with no suffix
- **THEN** it counts as source and test

#### Scenario: JSON that configures something
- **WHEN** a pull request changes `package.json`, `tsconfig.base.json`, `tofu/required-checks.json` and
  `.github/dependabot.json`
- **THEN** each counts as source and test

#### Scenario: Code in a fixtures folder
- **WHEN** a pull request changes `tests/fixtures/conftest.py`
- **THEN** it counts as source and test

#### Scenario: Prose and licences
- **WHEN** a pull request changes `README.md`, `contributing/runners.md`, `LICENSE`, `LICENSE.txt` and
  `openspec/changes/x/.openspec.yaml`
- **THEN** each is prose

#### Scenario: Code under openspec
- **WHEN** a pull request changes `openspec/changes/x/move_tests.py`
- **THEN** it counts as source and test

#### Scenario: A name that only starts like a licence
- **WHEN** a pull request changes `LICENSE.py` or `LICENSE_check.sh`
- **THEN** each counts as source and test

#### Scenario: A workflow or a kind the list doesn't name
- **WHEN** a pull request changes `.github/workflows/ci.yml` or a `.astro` page
- **THEN** each counts as source and test

#### Scenario: An empty file
- **WHEN** a pull request adds an empty `__init__.py`, which has no line to read
- **THEN** it has no kind, so reading it doesn't count towards the check

#### Scenario: Skip-listed and binary files
- **WHEN** a pull request changes `uv.lock`, beside its `pyproject.toml`, and a PNG
- **THEN** neither has a kind, since neither needs anything read

#### Scenario: The run's summary
- **WHEN** a review run finishes
- **THEN** its summary's table says, for each file, its kind and how it was read, and how many source and test files
  were read in full

#### Scenario: The list is changed
- **WHEN** a change edits the declared list, or the step's script, without moving the test's pin
- **THEN** `scripts/check.py` fails, naming the step whose script isn't the one pinned

## ADDED Requirements

### Requirement: A lock or state file is skipped only beside the file that owns it
Each skip list entry SHALL name a lock or state file and its owner: `uv.lock` and `pyproject.toml`,
`package-lock.json` and `package.json`, `.terraform.lock.hcl` and `terraform.tfstate` and any `*.tf`. Such a file
SHALL need nothing read only when its owner is in its folder at the commit it's read from (the base for a deleted
file). Elsewhere it SHALL be listed like any other file. The pairs SHALL be those auto-merge leaves out of its counts.

#### Scenario: State beside its configuration
- **WHEN** a pull request changes `tofu/terraform.tfstate` and `tofu/.terraform.lock.hcl`, and `tofu/` holds `*.tf`
  files
- **THEN** the list needs nothing read for either, and says each is on the skip list

#### Scenario: A lock file's name away from its owner
- **WHEN** a pull request adds `scripts/x/uv.lock` and `docs/terraform.tfstate`, and neither folder holds the file
  that owns it
- **THEN** the list names each to be read, as for any text file

#### Scenario: A deleted lock file and its owner
- **WHEN** a pull request deletes a package's `package.json` and its `package-lock.json`
- **THEN** the list needs nothing read for the lock file, since its owner was beside it at the base

#### Scenario: A lock file changed while its owner is deleted
- **WHEN** a pull request deletes `a/pyproject.toml` and changes `a/uv.lock`
- **THEN** the list names the lock file to be read, since its owner isn't beside it at the checked-out commit
