# guard-delivery Specification

## Purpose
How the guard reaches the repositories it governs. This repository is the single source of the guard's files, the
infrastructure App delivers them, a difference in a governed repository shows as drift, and a delivered file is
changed only at its source.

## Requirements

### Requirement: This repository is the source of the guard's delivered files
Each repository that receives the guard SHALL hold copies of the guard's files whose source is this repository. A
difference between a delivered file and its source SHALL appear in the plan, and an apply SHALL restore the source
content.

#### Scenario: A delivered file edited in a governed repository shows as drift
- **WHEN** someone changes `scripts/guard.py` in `troupe` directly
- **THEN** the next plan shows the file returning to its source content, and applying it restores that content

#### Scenario: A governed repository receives every delivered file
- **WHEN** the managed state is read after an apply
- **THEN** each governed repository other than this one has each delivered file, with the content of its source

### Requirement: The App delivers the guard straight to main
A delivery SHALL be committed to the governed repository's `main` by the infrastructure App, without a pull request.
Each delivery commit SHALL be a Conventional Commit naming the file and the content it delivers. A plan in which no
source changed SHALL deliver nothing.

#### Scenario: A delivery commit names what it delivers
- **WHEN** a changed source is applied
- **THEN** the governed repository's `main` gains a commit by the App whose message is a Conventional Commit naming
  the file and identifying its new content

#### Scenario: Nothing to deliver
- **WHEN** a plan runs and no delivered file's source has changed since the last delivery
- **THEN** the plan shows no change to any delivered file, and no governed repository gets a commit

### Requirement: Delivered files say where they come from
Each delivered file that can hold a comment SHALL carry a note naming this repository as its source and saying to
change it there, except the files OpenSpec generates, which SHALL stay exactly as OpenSpec writes them. Each governed
repository SHALL hold a delivered list of the files that are delivered to it.

#### Scenario: A delivered script names its source
- **WHEN** someone opens `scripts/guard.py` in `troupe`
- **THEN** its opening lines say it is delivered from `troupe-run/infrastructure` and is changed there

#### Scenario: A delivered skill is as OpenSpec wrote it
- **WHEN** someone opens `.agents/skills/openspec-propose/SKILL.md` in `troupe`
- **THEN** it holds no note, and regenerating it at the pinned version here reproduces it exactly

#### Scenario: The delivered files are listed
- **WHEN** a governed repository's delivered list is read
- **THEN** it names every file delivered to that repository, including itself

### Requirement: Delivered files are changed only at their source
In a governed repository that receives delivered files, a commit or an agent's edit that changes a delivered file
SHALL be refused, and the guard's GitHub check SHALL fail on such a commit unless its author is the App. That check
catches mistakes, not forgery. A change that gets past these, by any route, is drift: a plan of `main` SHALL show it
within a day, and an apply SHALL restore the file. The fix SHALL be to change the file in this repository.

#### Scenario: Committing a change to a delivered file
- **WHEN** a contributor in `troupe` commits a change to `.githooks/pre-commit`
- **THEN** the commit is refused, naming the rule and saying to change the file in `troupe-run/infrastructure`

#### Scenario: An agent edits a delivered file
- **WHEN** an agent in a Claude Code session in `troupe` edits `scripts/guard.py`
- **THEN** the edit is refused, naming the rule and the source repository

#### Scenario: A pushed change to a delivered file
- **WHEN** a branch is pushed to `troupe` carrying a commit, not made by the App, that changes a delivered file
- **THEN** the guard's GitHub check for that push fails and names the commit and the file

#### Scenario: A forged delivery author shows within a day
- **WHEN** a commit that changes a delivered file, with the App's bot email written in as its author, reaches
  `troupe`'s `main`
- **THEN** a plan of `main` within a day shows the file returning to its source content, and applying it restores
  that content

#### Scenario: A delivery passes the check
- **WHEN** the App's delivery commit is pushed to `troupe`'s `main`
- **THEN** the guard's GitHub check passes

#### Scenario: The source repository edits its own files
- **WHEN** a contributor in this repository commits a change to `scripts/guard.py` on a change's branch
- **THEN** this rule does not apply

### Requirement: A delivered file has its source's mode
Each delivered file SHALL have its source's file mode in every governed repository, so a hook that is executable here
is executable there. A difference SHALL appear in the plan as a pending change, for the owner's approval like any
other. After the approved apply, the infrastructure App SHALL set the mode on `main` in a Conventional Commit naming
each file. A plan with no difference SHALL set nothing.

#### Scenario: A hook delivered without its mode shows in the plan
- **WHEN** `main` is planned while `website` holds `.githooks/pre-push` as non-executable and its source is executable
- **THEN** the plan names `website` and `.githooks/pre-push` as a mode to set, and the run waits for the owner's
  approval even when OpenTofu has no other change

#### Scenario: The approved apply sets the mode
- **WHEN** the owner approves that plan and the apply succeeds
- **THEN** `website`'s `main` gains one commit by the App, a Conventional Commit naming each file whose mode it set,
  and each of those files now has its source's mode with unchanged content

#### Scenario: A repository newly added to the targets gets executable hooks
- **WHEN** an apply delivers the guard to a repository for the first time
- **THEN** after that apply, its delivered hooks are executable, without a second plan

#### Scenario: Modes that already match set nothing
- **WHEN** a plan runs and every delivered file in every target has its source's mode
- **THEN** the plan shows no mode to set, and no governed repository gets a commit for modes

#### Scenario: A mode changed in a governed repository shows within a day
- **WHEN** a delivered hook in `troupe` stops being executable on `main` by any route
- **THEN** the daily plan shows the mode to set, and applying it restores the source's mode

#### Scenario: A file changed since the plan isn't touched
- **WHEN** a delivered file's content in a target differs at apply time from what the plan read
- **THEN** its mode isn't set, the apply's run fails naming the repository and the file, and the next plan reads it
  again

### Requirement: A repository receives the guard only once it can run it
A repository SHALL be added to the guard's targets only after its `main` holds what the guard needs to run there: an
`openspec/` directory, a `scripts/check.py` that runs its checks, and contributor docs that say what to install. None
of the delivered files SHALL already exist in it.

#### Scenario: The website's first commit after delivery is checked
- **WHEN** the guard has been delivered to the website and a contributor commits on a branch named after an OpenSpec
  change in it
- **THEN** the commit hook runs the website's `scripts/check.py` and allows the commit only if it passes

#### Scenario: A delivery never overwrites a file the repository wrote
- **WHEN** a plan adds a repository to the guard's targets and that repository already has a file at a delivered
  path
- **THEN** the apply fails for that file rather than replacing it, and the owner resolves it in the repository first

### Requirement: The delivered guard check takes Node from the repository's .nvmrc
The `guard` workflow SHALL set up Node from the `.nvmrc` of the repository it runs in, when that repository has one,
and from the workflow's own pinned version only when it hasn't. No step of the workflow SHALL name a Node version as
an input, and the workflow SHALL NOT change or commit a repository's `.nvmrc`. The pin SHALL be declared in one place
in the workflow.

#### Scenario: A repository that keeps its Node version in .nvmrc
- **WHEN** the `guard` check runs in `website`, whose `.nvmrc` says `22`
- **THEN** it installs the OpenSpec CLI on Node 22, read from that `.nvmrc`

#### Scenario: A repository with no .nvmrc
- **WHEN** the `guard` check runs in `troupe` or this repository, neither of which has an `.nvmrc`
- **THEN** it installs the OpenSpec CLI on the workflow's pinned Node version, and the run's commits are unchanged

#### Scenario: The delivered workflow passes a rule against workflow-named Node versions
- **WHEN** a check reads every step of the delivered `.github/workflows/guard.yml`, ignoring each step's `if:`
- **THEN** every `actions/setup-node` step has `node-version-file: .nvmrc` and no `node-version` input, and no other
  step has a `node-version` input

#### Scenario: A change here that names a Node version again
- **WHEN** a commit in this repository gives a step of `.github/workflows/guard.yml` a `node-version` input
- **THEN** this repository's tests fail, naming the step, before the file can be delivered

### Requirement: The quality-gate module is delivered with the guard's files
The module that measures the quality gates (spec: quality-gates) SHALL be one of the delivered files, so every
governed repository measures coverage, complexity and advisories the same way. Each repository's
`quality-gates.toml` SHALL NOT be delivered: its thresholds and baselines are its own.

#### Scenario: The gate module reaches every target
- **WHEN** a change to `scripts/quality_gates.py` is merged here and its plan applied
- **THEN** troupe, website and claude-plugins each get a delivery commit with the new content, and their delivered
  lists name it

#### Scenario: A repository's thresholds stay its own
- **WHEN** website's `quality-gates.toml` sets a different complexity limit from this repository's
- **THEN** no plan shows a change to it, and website's check uses its own limit

### Requirement: Delivered Python type-checks for Windows before it's delivered
This repository's check SHALL type-check every Python file it delivers to another repository (named in
`tofu/guard_delivery.tf`) as Windows sees it, on every OS the check runs on, so code that only type-checks on POSIX
fails here and never reaches a receiving repository's Windows check.

#### Scenario: A delivered file uses a POSIX-only module unguarded
- **WHEN** a delivered file uses `resource.setrlimit` without narrowing on `sys.platform`
- **THEN** this repository's check fails, naming the file and line, before any delivery

#### Scenario: A file delivered later
- **WHEN** a Python file is added to the delivered lists in `tofu/guard_delivery.tf`
- **THEN** the check type-checks it for Windows too, with no second list to update

#### Scenario: The mutation plugin on Windows
- **WHEN** troupe's Windows check type-checks the delivered `scripts/mutation_children.py`
- **THEN** it passes, and the per-mutant cap does nothing on Windows, where no mutation run happens

### Requirement: The runner-capacity script and workflow are delivered with the guard's files
The script that recognises a job that never got a runner, and the workflow that re-runs and reports such runs (spec:
runner-capacity), SHALL be among the guard's delivered files. Then every governed repository judges never-started
jobs by one definition, and the definition changes only here.

#### Scenario: Every target gets the capacity files
- **WHEN** a change to `scripts/runner_capacity.py` or `.github/workflows/rerun-capacity.yml` is merged here and its
  plan applied
- **THEN** troupe, website and claude-plugins each get a delivery commit with the new content, and their delivered
  lists name both files

#### Scenario: A change to a delivered capacity file runs the guard's legs
- **WHEN** a pull request here changes `scripts/runner_capacity.py`
- **THEN** its CI runs the guard's tests on every OS, as for any other delivered file

### Requirement: A delivery is checked against each target's main before it's applied
Before a change to delivered files can merge, and again on `main` before its plan is applied, CI SHALL check what
the delivery would write to each target. It SHALL take the target's current `main`, write the delivered contents
over it, remove any delivered file the delivery would drop, and run that target's fast checks there. The run SHALL
fail if any check fails.

#### Scenario: A delivery that breaks a target's tests
- **WHEN** a pull request changes a delivered hook so that a test in troupe that reads delivered files fails on
  troupe's `main` with the new hook in place
- **THEN** the pull request's delivery preview fails, and the pull request can't merge

#### Scenario: A new delivered file that a target's check rejects
- **WHEN** a pull request adds a Python file to the delivered files, and troupe's `main` has a check that fails
  while that file is in place
- **THEN** the delivery preview fails for troupe

#### Scenario: A target moves after the pull request merged
- **WHEN** a pull request's preview passed, and a target's `main` then changed so that the same delivery breaks it
- **THEN** the preview on the push to infrastructure's `main` fails, so the run that `main`'s plan waits for is red

### Requirement: The preview reads what the apply delivers
The delivered contents the preview writes SHALL come from the same declarations the apply reads: each target, each
file and each file's content. No list of delivered files SHALL be kept for the preview.

#### Scenario: A file joins the delivery
- **WHEN** a pull request adds a file to the guard's delivered files
- **THEN** the preview writes that file to every target that receives it, with no other edit

#### Scenario: A target leaves the mutation list
- **WHEN** a pull request removes a target from the repositories the mutation report is delivered to
- **THEN** the preview removes the mutation report's files from that target before running its checks

### Requirement: A target the delivery doesn't change is not checked
When every file the delivery would write to a target already has that content on the target's `main`, and no
delivered file would be removed, the preview SHALL skip that target and say so.

#### Scenario: A pull request that changes no delivered file
- **WHEN** a pull request changes only `tofu/dns.json`
- **THEN** no target's checks run, and the preview passes, saying each target is unchanged

### Requirement: Each target owns its delivery checks behind one entry point
Each guard target SHALL decide its own fast checks and run them from `uv run scripts/check.py --delivery`, run from
its root after the delivered contents are written. The preview SHALL run only that command, and SHALL treat exit 0
as a pass and any other exit as a failure. This repository SHALL keep no list of a target's checks.

#### Scenario: A target changes what it checks
- **WHEN** troupe adds a test that reads a delivered file to what `scripts/check.py --delivery` runs
- **THEN** the next preview runs it, with no change in this repository

#### Scenario: The entry point passes
- **WHEN** a target's `uv run scripts/check.py --delivery` exits 0 on the overlaid checkout
- **THEN** the preview passes for that target

#### Scenario: A delivered behaviour no target test exercises
- **WHEN** a delivery breaks a delivered function that none of a target's own checks reach, such as
  `quality_gates.delivered_paths` in troupe (found by troupe#622)
- **THEN** the preview passes for that target. A passing preview means the target's own checks pass with the
  delivery in place, not that every delivered behaviour was checked. This repository's tests cover the delivered
  files at their source.

### Requirement: A target without the entry point is an error, never a skip
A target that the delivery changes and whose `main` has no `scripts/check.py` SHALL fail the preview, naming the
target and the missing entry point. A `scripts/check.py` that refuses `--delivery` SHALL fail it too, with its
output shown.

#### Scenario: No check.py
- **WHEN** the delivery changes a target whose `main` has no `scripts/check.py`
- **THEN** the preview fails, naming the target and `scripts/check.py --delivery`

#### Scenario: A check.py without --delivery
- **WHEN** a target's `scripts/check.py` exits non-zero with a usage error for `--delivery`
- **THEN** the preview fails for that target, and the log holds the usage error

### Requirement: A preview failure names the target and the entry point
A failed preview SHALL name the target, the command and its exit status, and show the command's output.

#### Scenario: troupe's python-support tests fail
- **WHEN** troupe's python-support tests fail during the preview
- **THEN** the run fails with a message naming troupe and `scripts/check.py --delivery`, and the log holds
  pytest's output

### Requirement: The guard is delivered to troupe, the website and claude-plugins
The guard SHALL be delivered to `troupe`, `website` and `claude-plugins`, and to no other repository. This repository
is governed too, as the guard's source. The list of repositories that receive it SHALL be declared in one place.

#### Scenario: Every governed repository receives the guard
- **WHEN** the managed state is read after an apply
- **THEN** `troupe`, `website` and `claude-plugins` each hold every delivered file with its source content, and no
  other repository holds any

#### Scenario: The website's delivered list names its files
- **WHEN** the website's `.github/guard-delivery.json` is read
- **THEN** it names this repository as the source and lists exactly the files delivered to it

#### Scenario: claude-plugins's check sees what was delivered
- **WHEN** the guard has been delivered to claude-plugins and its `scripts/check.py` runs
- **THEN** it finds `.github/guard-delivery.json` and the quality-gate measures together, leaves every delivered file
  out of its own complexity and size gates, and passes on the delivered `main`

#### Scenario: claude-plugins gets no mutation report
- **WHEN** what claude-plugins receives is read from the delivery's locals
- **THEN** it holds the guard's files and its list, and none of the pull request mutation report's files, since
  `scripts/mutation.json` doesn't name it

### Requirement: Each target's Claude settings are delivered from its own generated copy
`.claude/settings.json` SHALL be delivered to each guard target from the copy generated for that target (spec:
claude-plugins), not from this repository's own file. Every other delivered file SHALL keep one source shared by
every target. The delivery preview SHALL write the same per-target copy the apply delivers.

#### Scenario: troupe and website receive different settings
- **WHEN** the delivery's locals are evaluated
- **THEN** troupe's `.claude/settings.json` is troupe's generated copy, which enables `troupe-decisions@troupe-run`,
  and website's is website's, which doesn't

#### Scenario: A changed policy reaches only the targets it changes
- **WHEN** a pull request enables a plugin for website alone and regenerates the settings
- **THEN** the delivery changes website's `.claude/settings.json` and no other target's, and the preview runs only
  website's checks

#### Scenario: A target with no generated copy
- **WHEN** a repository is added to the guard's targets with no generated settings
- **THEN** evaluating the delivery fails, naming the missing file, before any plan can deliver it

### Requirement: OpenSpec's skills are delivered with the guard's files
The regular files OpenSpec generates under `.agents/skills/` SHALL be among the guard's delivered files: each skill's
`SKILL.md` and `references/`, and `.openspec-target`. They SHALL be delivered from this repository's copy, generated
at the version `guard.yml` pins. Each target's `openspec/config.yaml` and `.claude/skills/` links SHALL NOT be
delivered: the config is its own, and the links are symlinks, which a delivery can't write.

#### Scenario: A move of the pin regenerates once
- **WHEN** the pin moves and this repository's skills are regenerated at the new version
- **THEN** the plan delivers the changed skill files to troupe, website and claude-plugins, and their delivered lists
  name them

#### Scenario: A target's links and config stay its own
- **WHEN** website's `.claude/skills/openspec-propose` link or its `openspec/config.yaml` differs from this repository's
- **THEN** no plan shows a change to it

#### Scenario: Skill files a target already holds are adopted
- **WHEN** the skills first join the delivered files, and troupe already holds
  `.agents/skills/openspec-propose/SKILL.md` but not the router's `.agents/skills/openspec/SKILL.md`
- **THEN** the plan imports the first and updates it in place, and creates the second

### Requirement: Every skill has its link from .claude/skills
The guard's GitHub check SHALL fail, under `skill-links`, when a skill folder in `.agents/skills/` at the head commit
has no `.claude/skills/<name>` in the same tree that is a symlink to exactly `../../.agents/skills/<name>`. It SHALL
name each skill at fault, what it found, and the fix. A skill the guard names as pending MAY lack its link, and SHALL
still fail with a wrong one. It's checked only on GitHub, so it isn't overridable.

#### Scenario: A skill without its link
- **WHEN** a push leaves `.agents/skills/openspec-propose/SKILL.md` with no `.claude/skills/openspec-propose`
- **THEN** the `guard` check fails under `skill-links`, naming `openspec-propose`, that the link is missing, and the
  link to add

#### Scenario: A link that points elsewhere
- **WHEN** `.claude/skills/openspec-explore` is a symlink to `../../.agents/skills/openspec-propose`
- **THEN** the check fails naming `openspec-explore` and the target it found

#### Scenario: A link that isn't a symlink
- **WHEN** `.claude/skills/openspec-explore` is a regular file holding `../../.agents/skills/openspec-explore`
- **THEN** the check fails naming `openspec-explore` and saying it isn't a symlink

#### Scenario: A pending skill's link not added yet
- **WHEN** the guard names a skill as pending and a repository has its folder in `.agents/skills/` with no link
- **THEN** the check passes, and says the link is pending

#### Scenario: The router's link is required
- **WHEN** a repository has `.agents/skills/openspec/SKILL.md` and no `.claude/skills/openspec`
- **THEN** the check fails naming `openspec`, as for any other skill: the guard names no skill as pending

### Requirement: OpenSpec keeps its skills in the repository
In a repository with an `openspec/` root at the head commit, the guard's GitHub check SHALL fail, under
`skills-scope`, unless `openspec/config.yaml` there sets the top-level `skillsScope` exactly once, to `project`. It
SHALL name the file, what it found (no file, no setting, more than one, or the value), and the fix:
`skillsScope: project` as a top-level line. A repository with no `openspec/` root passes. It's checked only on GitHub,
so it isn't overridable.

#### Scenario: The setting is there
- **WHEN** `openspec/config.yaml` has the line `skillsScope: project`
- **THEN** `skills-scope` passes

#### Scenario: The setting is missing
- **WHEN** `openspec/config.yaml` has no top-level `skillsScope`
- **THEN** the check fails under `skills-scope`, naming `openspec/config.yaml`, that the setting is missing, and the
  line to add

#### Scenario: Another scope
- **WHEN** `openspec/config.yaml` says `skillsScope: global`
- **THEN** the check fails naming the file, the value `global`, and `skillsScope: project` as the fix

#### Scenario: The setting twice
- **WHEN** `openspec/config.yaml` sets the top-level `skillsScope` on two lines
- **THEN** the check fails naming the file and that it's set more than once, even when both say `project`

#### Scenario: No config file
- **WHEN** a repository has `openspec/` but no `openspec/config.yaml`
- **THEN** the check fails naming the missing file

#### Scenario: Not an OpenSpec repository
- **WHEN** the head commit has no `openspec/` folder
- **THEN** `skills-scope` passes

### Requirement: The CI paths script is delivered with the guard's files
The script that says which paths a pull request's CI scopes by (spec: ci-paths) SHALL be among the guard's
delivered files, so every governed repository's CI decides it by one definition, changed only here.

#### Scenario: Every target gets the script
- **WHEN** a change to `scripts/ci_paths.py` is merged here and its plan applied
- **THEN** troupe, website and claude-plugins each get a delivery commit with the new content, and their delivered
  lists name it

#### Scenario: A change to the script runs the guard's legs
- **WHEN** a pull request here changes `scripts/ci_paths.py`
- **THEN** its CI runs the guard's tests on every OS, as for any other delivered file

### Requirement: The guard's modules are delivered with it
The guard SHALL be able to span several files, and every file it imports from this repository SHALL be one of its
delivered files, so a fresh clone of each governed repository runs every hook. A module the guard imports that isn't
delivered SHALL fail this repository's tests before any delivery.

#### Scenario: A fresh clone of a target runs the guard
- **WHEN** a plan that delivers the guard is applied, and troupe, website or claude-plugins is cloned afresh
- **THEN** each of the guard's entry points (`pre-commit`, `commit-msg`, `pre-push`, `claude-pre-tool-use`,
  `claude-session-start`, `ci`, `check-scope`) runs there, with nothing to install

#### Scenario: A module added to the guard but not delivered
- **WHEN** a change here makes `scripts/guard.py` import a new `scripts/guard_*.py` module without adding it to the
  delivered files
- **THEN** this repository's tests fail, naming the module, before the change can merge

#### Scenario: A module's change runs the guard's legs
- **WHEN** a pull request here changes only one of the guard's modules
- **THEN** CI runs every leg the guard's tests need, as for a change to `scripts/guard.py`

### Requirement: A delivered workflow never triggers on pull_request_target
A delivered workflow SHALL NOT trigger on `pull_request_target`, which GitHub blocks on a public repository without an
Actions event policy allowing it, since the repositories it reaches hold no such policy. A workflow kept here SHALL
trigger on it only when a policy declared in the drift check allows that event for that workflow. `scripts/check.py`
SHALL fail otherwise, naming the workflow.

#### Scenario: A delivered workflow on pull_request_target
- **WHEN** a delivered workflow triggers on `pull_request_target`, even with a declared policy naming it
- **THEN** `scripts/check.py` fails, naming the workflow and saying its targets hold no policy

#### Scenario: A new workflow on pull_request_target
- **WHEN** a change adds a workflow here that triggers on `pull_request_target`, and no declared policy names it
- **THEN** `scripts/check.py` fails, naming the workflow and saying GitHub won't start it without a policy

#### Scenario: The pull request plan
- **WHEN** `scripts/check.py` runs on `main`
- **THEN** `tofu-pr-plan.yml` passes, since the declared "pull request plan" policy allows it

### Requirement: A target's tests build delivered wording from the delivered file
A receiving repository's own tests SHALL check what it owns: how it calls a delivered script, which case was hit,
and which of its values appear. Where a test needs a delivered sentence, it SHALL build the expected value from the
delivered file, through a constant it exports or a function called with the test's own inputs, never a copy of the
text. The exact wording SHALL be tested only in this repository.

#### Scenario: A delivery rewords a message a target checks
- **WHEN** this repository rewords the line `runner_capacity.py legs` prints for a leg that never got a runner, and
  troupe's test of its capacity step builds its expected line from the delivered script
- **THEN** troupe's delivery preview passes with the new wording

#### Scenario: A target passes the wrong value
- **WHEN** troupe's `ci.yml` passes the capacity step the wrong attempt, and its test builds the expected line from
  the delivered script with the attempt the run really had
- **THEN** troupe's test fails, because the printed line differs

#### Scenario: A target retypes a delivered constant
- **WHEN** a target's test needs `runner_capacity.py`'s capacity marker
- **THEN** it imports the constant rather than typing its text

### Requirement: A delivered script exports the sentences a target needs
A delivered script SHALL expose, as a public constant or function, each sentence a target's test needs that the
target can't get by calling one of its public functions with its own inputs. Its tests in this repository SHALL pin
that wording, so a rewording here changes one test here and none in a target.

#### Scenario: A sentence built inside a larger function
- **WHEN** a target's test needs the whole line `runner_capacity.py legs` prints, which `legs` builds as it runs
- **THEN** `runner_capacity.py` exports a function that builds that line from the job's name and the next step, and
  `legs` prints with it

#### Scenario: A sentence a public function already returns
- **WHEN** a target's test needs the problem `scripts/check-paths.toml` gets for an entry with a wildcard
- **THEN** it builds the expected text by parsing the same declaration with the delivered parser, and no new export
  is added

### Requirement: The guard flags a test that copies delivered wording
In a repository that receives the guard, the commit hook and the guard's GitHub check SHALL flag a test file, not
itself delivered, holding a string that shares a run of at least 5 words with a string in a delivered Python file,
unless the repository's own code holds that run's 4-word parts. Docstrings SHALL NOT count. Each flag SHALL name the
test's file and line, the copied words, the delivered file, and the name to import or call instead.

#### Scenario: A test copies a delivered sentence
- **WHEN** a contributor in troupe commits a test asserting `"the merge queue drops this entry, and auto-merge
  re-queues #608"` is in the output
- **THEN** the guard flags the test's file and line, the words copied, `scripts/runner_capacity.py`, and
  `runner_capacity.next_step` as the function to build the text from

#### Scenario: A test builds the text from the delivered script
- **WHEN** a test's expected line is `runner_capacity.leg_line(name, runner_capacity.next_step(leg, now))`
- **THEN** the rule doesn't flag it

#### Scenario: A short copy
- **WHEN** a test asserts `"if nothing else failed"`, 4 words from `runner_capacity.py`
- **THEN** the rule doesn't flag it

#### Scenario: A test checks the target's own words
- **WHEN** a troupe test asserts a sentence troupe's own `scripts/check.py` prints, and a delivered file happens to
  hold the same words
- **THEN** the rule doesn't flag it

#### Scenario: The source repository
- **WHEN** a contributor in this repository commits a test that pins `runner_capacity.py`'s wording
- **THEN** the rule doesn't apply, since nothing here is delivered

### Requirement: The delivered-wording rule refuses
In a repository that receives the guard, a flag from the `delivered-wording` rule SHALL refuse: the commit hook SHALL
refuse the commit, and the `guard` check SHALL fail, under the rule's name, listing every copy and what to import
instead.

#### Scenario: A commit adds a test that copies wording
- **WHEN** a contributor in website commits a change to `scripts/tests/test_ci_scope.py` that asserts a `ci_paths.py`
  sentence of at least 5 words
- **THEN** the commit is refused under `delivered-wording`, naming the file and line, the words, and what to import
  instead

#### Scenario: The check on a pull request that copies wording
- **WHEN** a troupe pull request changes a test that copies delivered wording
- **THEN** the `guard` check fails under `delivered-wording`, naming the file and line

#### Scenario: A test that builds its text from the delivered script
- **WHEN** a troupe commit changes a test whose expected text comes from `runner_capacity.next_step`
- **THEN** the commit is made, with no refusal or warning
