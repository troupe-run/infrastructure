# Tool versions

This is the part of the development workflow that pins the tools every governed repository runs: the OpenSpec CLI
and its skills, the guard check's Node, and the supported Python. The guard's rules and the rest of the workflow are in
[development-workflow.md](development-workflow.md).

## Moving the OpenSpec version

`openspec-strict` runs the OpenSpec CLI at the version `.github/workflows/guard.yml` pins (`OPENSPEC_VERSION`). The
pin moves by pull request here, whose `guard` check validates every spec and active change here with the new version.
The same delivery takes it to every other governed repository, where it lands on `main` with no pull request, so a
stricter version can turn their `main` red at once. OpenSpec's skills are delivered from here too: the regular files
`openspec update` writes under `.agents/skills/` (each skill's `SKILL.md` and `references/`, and `.openspec-target`), so
every repository has the skills of the version CI pins. Each repository keeps its own `openspec/config.yaml` and its
own `.claude/skills/<name>` links, which are symlinks a delivery can't write; `skill-links` fails a repository whose
skill has no link. So a move goes like this:

1. **Work out the full diff first.** In a scratch copy of each governed repository's `main`, run
   `npx --yes @fission-ai/openspec@<new> update`, then `npx --yes @fission-ai/openspec@<new> init --scope project
   --tools claude` (it keeps `skillsScope: project` in `openspec/config.yaml`, so no one is asked where the skills
   live), and read the whole diff. An update can change more than the skills' `generatedBy` stamp: 2.4.1 rewrote the
   six skills, and added a seventh, its link and a config line. Name what it changes in the pull request.
2. **Validate.** Run the new version's `openspec validate --all --strict` over each governed repository's `main` and
   over each open pull request that touches `openspec/`, and name any failure in the pull request. Do this again
   before asking for the delivery plan's approval.
3. **Move the pin and regenerate here**, in one pull request: the same two commands in this repository. A new file
   under `.agents/skills/` joins `guard_files` in `tofu/guard_delivery.tf`. The delivery takes the pin and the skills
   to every governed repository.
4. **Anything else, per repository.** What step 1's diff changes outside the delivered files, such as a new skill's
   `.claude/skills/` link or a config line, gets a small pull request in each repository, blocked by the move's issue.
   A new skill's link may be missing until then only if `SKILL_LINKS_PENDING` in `scripts/guard_github.py` names it. The
   set is empty between moves (#579): the move adds the name, and a last pull request, blocked by the follow-ups,
   empties it again.

Dependabot doesn't read a workflow's `env`, so it never proposes a new version. Instead, every Monday
`.github/workflows/openspec-pin.yml` compares the pin with npm's latest `@fission-ai/openspec`, and while the pin is
behind it keeps one "OpenSpec pin is behind" issue on the board, closed once the pin catches up (spec:
dependency-updates). The check never moves the pin: a move is a pull request that follows this procedure.

## The guard check's Node version

The CLI runs on the Node of the repository's `.nvmrc`, where it has one. That keeps a repository's Node version in one
place. Where there's no `.nvmrc`, the workflow writes its own pin (`NODE_VERSION`) to one in the run's checkout, and
never commits it. No step names a Node version as an input, because website's test refuses any workflow that does
(troupe-run/website#4, #155). `scripts/tests/test_guard_workflow.py` holds `guard.yml` to that rule.

## Supported Python

**troupe-run supports one Python version at a time: 3.15 today.** Everything the org tests on, runs or delivers uses
it: troupe, the scripts and hooks here, and what this repository delivers to troupe, website and claude-plugins. The
owner decided this on 2026-12-16 (#589), replacing troupe's "current release and the one before it" (troupe#593).

**When a new CPython version releases, there's a transition period with both.** The owner starts it and sets its end;
while it runs, its end is recorded here:

- *Transition: none under way.*

During a transition, the new version is tested beside the supported one: this repository's guard-test matrix names
both, and troupe adds it to its matrices and its `requires-python`. Pins stay on the supported Python. At the end,
the older version is dropped, in this order: this repository moves its `requires-python`, every pin and its matrix
to the new version, and the delivery lands, while troupe still supports both, so troupe's check, which accepts a
delivered pin that's one of its supported versions, stays green. Only then does troupe drop the older version.

There's no transition before 3.16. When 3.16 releases, the steps are: record the transition and its end above; add
`"3.16"` to `ci.yml`'s guard-test matrix and move its Linux exclude and the `check` job's `python-version` to 3.16;
at the end, move `requires-python`, ruff's and mypy's targets and every pin to 3.16, drop `"3.15"` from the matrix,
and clear the transition line.

### How every place names it

Every script here, and every script and inline step delivered from here, runs on the supported Python: the lower
bound of this repository's `requires-python` (spec: python-pin). Nothing runs on the runner's own `python3`, or on
whatever interpreter uv finds first: the hooks, `.claude/settings.json` and every workflow step name it, as
`uv run --no-project --python 3.15 ...`, or as a step's `shell`. A workflow's call adds `--no-config`, so it reads no
`uv.toml` a pull request might add; a hook keeps the contributor's own uv settings. So a contributor needs that Python
available to uv. uv downloads it when it's missing; offline, a hook fails with uv's error naming the version until
it's installed (`uv python install 3.15`).

`scripts/python_pin.py`, run by the check, fails on any pin that differs from `requires-python`, any
`uv run --no-project` that names no Python (or, in a workflow, no `--no-config`), any bare `python3` in a workflow,
a guard-test matrix that isn't the supported Python alone (or it and the next version, during a transition), and a
setup-uv `python-version` the matrix doesn't name. The check doesn't know a transition's end date: a check that failed
on a date would fail every unrelated pull request that day, so the end is kept here and on the transition's issue.

