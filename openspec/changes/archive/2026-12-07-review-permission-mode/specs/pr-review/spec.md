## ADDED Requirements

### Requirement: The review runs only its listed tools
A review run SHALL set Claude's permission mode itself, to one that refuses every tool call outside its listed
tools without asking, whatever mode the pinned action would otherwise choose. The review SHALL NOT run a
repository's tests, checks or any other code from the pull request: CI's `check` does that. A refused call SHALL be
named in the run's log.

#### Scenario: The review is asked to run the tests
- **WHEN** a review session tries to run `uv run scripts/check.py`, or any command that isn't one of its listed `gh`
  reads
- **THEN** the call is refused without running, and the run's log names it as a refused tool call

#### Scenario: The action changes its default mode
- **WHEN** a new version of the pinned action adds a permission mode of its own, such as `auto`, to the review's
  arguments
- **THEN** the review's own mode, which comes after the action's, is the one Claude runs in

#### Scenario: The mode is dropped or widened
- **WHEN** a change removes the review's permission mode, sets it to another value, sets it twice, or gives the action
  a `settings` input
- **THEN** `scripts/check.py` fails, naming what changed

### Requirement: The review treats .claude-pr/ as the action's copy
The review's prompt SHALL say that the pinned action restores its listed paths from the base before Claude starts and
keeps the pull request's copies under `.claude-pr/`. It SHALL say that `.claude-pr/` isn't part of the repository's
tree: a count or walk of the tree leaves it out, and the pull request's version of a restored path is read there.

#### Scenario: A pull request that changes .claude/
- **WHEN** a pull request changes a skill under `.claude/skills/`, and a test counts the repository's skills
- **THEN** the review neither runs the test nor counts the `.claude-pr/` copies as the repository's, so it reports no
  failure that comes from the duplicates

#### Scenario: The prompt names every restored path
- **WHEN** the prompt says which paths the action restored
- **THEN** it names each one the workflow lists as restored, not only `CLAUDE.md` and `.claude/`
