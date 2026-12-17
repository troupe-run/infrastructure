# pull-requests Specification

## Purpose
What happens to a pull request between its review and its merge: an agent keeping its own branch
current with a lease push, the issues it waits on, and the merge queue's re-check. Claude's review is `pr-review`,
the merge gates are `quality-gates`, and auto-merge is `auto-merge`.

## Requirements

### Requirement: An agent force-pushes only its own pull request's branch, with a lease on its tip
In a Claude Code session, the guard SHALL refuse every `git push` that can rewrite a remote branch, except
`git push --force-with-lease=<branch>:<sha> origin <branch>` (or `origin HEAD:<branch>`), where `<branch>` is the
checked-out branch, has an open pull request in the same repository, isn't the default branch or protected on GitHub,
and `<sha>` is its full tip on GitHub now. Each refusal's fix SHALL give the allowed command with its values filled in.

#### Scenario: The lease push of the agent's own pull request's branch
- **WHEN** an agent on branch `fold-fixes`, which has an open pull request in this repository and no ruleset or branch
  protection, runs `git push --force-with-lease=fold-fixes:<the 40-digit SHA of its tip on GitHub> origin fold-fixes`
- **THEN** the command is allowed
- **AND** the same holds for `origin HEAD:fold-fixes`, with `--force-if-includes` added, or through `git -C <path>`
  naming the worktree

#### Scenario: A force without a lease
- **WHEN** an agent runs `git push -f`, `git push --force origin fold-fixes`, `git push origin +fold-fixes`,
  `git push origin +HEAD:fold-fixes`, `git push --mirror`, or `git push --force-if-includes origin fold-fixes`
- **THEN** the command is refused, and the fix gives the lease command with the branch and the SHA of
  `origin/fold-fixes` written out

#### Scenario: A lease that doesn't name the full SHA
- **WHEN** an agent runs `git push --force-with-lease`, `git push --force-with-lease=fold-fixes origin fold-fixes`, or
  a lease naming an abbreviated SHA or a ref such as `origin/fold-fixes`
- **THEN** the command is refused, saying a lease without a written SHA is checked against the remote-tracking ref,
  which a fetch can quietly bring up to date, and the fix gives the command with the full SHA written out

#### Scenario: The branch moved on GitHub
- **WHEN** an agent's lease names a full SHA that isn't the branch's tip on GitHub
- **THEN** the command is refused, and the fix says someone pushed since: fetch, look at what's new, and rebase onto it
  before leasing the new tip

#### Scenario: The default branch
- **WHEN** an agent force-pushes `main`, or the repository's default branch by any name, with any lease
- **THEN** the command is refused, and the fix says the default branch is changed only through a merged pull request

#### Scenario: A protected branch
- **WHEN** an agent force-pushes a branch that GitHub reports as protected, such as release-please's
  `release-please--branches--main` or a Dependabot branch
- **THEN** the command is refused, and the fix says the branch belongs to the App that writes it, or to the owner

#### Scenario: Another branch than the checked-out one
- **WHEN** an agent on `fold-fixes` runs a lease push of `other-change`, or of `HEAD:other-change`
- **THEN** the command is refused, and the fix says a worker force-pushes only the branch it has checked out

#### Scenario: A branch with no open pull request here
- **WHEN** the branch has no open pull request, or only one from a fork, or only one in another repository
- **THEN** the command is refused, and the fix says to open the draft pull request first, or ask the owner

#### Scenario: Another remote
- **WHEN** an agent runs the lease push to a remote other than `origin`, or to a URL
- **THEN** the command is refused, and the fix gives the command with `origin`

#### Scenario: Anything added to the allowed shape
- **WHEN** the lease push carries another option or refspec, such as `--tags`, `--all`, `-u`, `--delete` or a second
  branch
- **THEN** the command is refused, and the fix gives the allowed command on its own

#### Scenario: An ordinary push
- **WHEN** an agent runs `git push`, `git push origin fold-fixes` or `git push -u origin fold-fixes`
- **THEN** this rule doesn't judge it

#### Scenario: A deletable throwaway repository
- **WHEN** `origin` is `troupe-run/infra-probe-<anything>`, and an agent force-pushes there in any shape
- **THEN** the command is allowed, as its other writes are

#### Scenario: A kept throwaway repository
- **WHEN** `origin` is `troupe-run/spike-<anything>` or `troupe-run/bakeoff-<anything>`
- **THEN** a force-push there is judged as in any governed repository

#### Scenario: The owner's own terminal
- **WHEN** the owner force-pushes from their own terminal, outside a Claude Code session
- **THEN** no git hook refuses it for being a force-push

### Requirement: A force-push the guard can't check against GitHub is refused
When the guard can't read from GitHub what the allowed force-push depends on (the open pull request, the branch's tip,
whether it's protected, the default branch), it SHALL refuse the force-push and say what it couldn't read. It SHALL
NOT fall back to allowing it.

#### Scenario: No gh, or no network
- **WHEN** `gh` isn't on `PATH`, or the read fails or takes longer than the guard's GitHub read limit
- **THEN** the lease push is refused, naming what couldn't be read, and the fix says to retry once `gh` can reach
  GitHub, or ask the owner

#### Scenario: origin doesn't name a GitHub repository
- **WHEN** `origin`'s URL doesn't name a repository on github.com
- **THEN** the lease push is refused, saying the guard can't tell which repository it would rewrite

### Requirement: The guard grants an agent's lease push of its own pull request's branch
In a Claude Code session, the guard SHALL grant the lease push that "An agent force-pushes only its own pull request's
branch, with a lease on its tip" allows, so it runs without a prompt or auto mode's check. As for a `gh` grant, only a
guard whose every file is identical to `origin/main`'s SHALL grant it, and a person's own `deny` and `ask` rules SHALL
still apply.

#### Scenario: A worker folds review fixes
- **WHEN** an agent runs the allowed lease push of its own pull request's branch, with the guard matching `origin/main`
- **THEN** the command runs without a prompt, in auto mode as well

#### Scenario: A force-push in a throwaway repository
- **WHEN** an agent force-pushes in `troupe-run/infra-probe-<anything>`
- **THEN** the guard allows it but doesn't grant it, and Claude Code decides as it does today

#### Scenario: A guard edited on a branch
- **WHEN** the running `scripts/guard.py`, or any of the modules it imports, differs from the one on `origin/main`
- **THEN** the guard doesn't grant the lease push, and still refuses every other force-push

### Requirement: The workflow says how to link a blocker in another repository
The workflow docs SHALL say how to mark an issue as blocked by an issue in another repository: the
`gh issue edit` command with the blocker written as its issue URL, and `--remove-blocked-by` to undo it. It SHALL say
that the `owner/repo#m` form is refused, that the blocker must be an issue and not a pull request, that any session
may run it, and that the REST dependencies call is not the route.

#### Scenario: A worker's issue waits on an issue in another repository
- **WHEN** a worker's infrastructure issue can't start until a troupe issue is done
- **THEN** the workflow tells it to run
  `gh issue edit <n> -R troupe-run/infrastructure --add-blocked-by https://github.com/troupe-run/troupe/issues/<m>`,
  and says the worker may run it itself

#### Scenario: The blocker is a pull request
- **WHEN** the work being waited on is a pull request
- **THEN** the workflow says a pull request can't be a blocker, and to link the issue that pull request closes

#### Scenario: The short form
- **WHEN** someone writes the blocker as `troupe-run/troupe#<m>`
- **THEN** the workflow has already said that gh refuses that form, and to write the issue's URL

#### Scenario: The REST dependencies call
- **WHEN** someone reaches for `gh api -X POST repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by`
- **THEN** the workflow has already said it isn't the route, the guard refuses it, and `gh issue edit` does the same

### Requirement: A pull request can't merge while an issue it closes is blocked
The GitHub check SHALL fail under `blocked-by` when an issue a pull request closes is blocked by an issue that's still
open, in any repository. The closed issues SHALL be read as `pr-closes-issue` reads them. Every open blocker SHALL
count, whatever its type. The refusal SHALL name the closed issue, the blocker and the fix.

#### Scenario: Blocked by an open issue in another repository
- **WHEN** a troupe pull request's description says `Closes #278`, and troupe-run/troupe#278 is blocked by
  troupe-run/infrastructure#272, which is open
- **THEN** the GitHub check fails under `blocked-by`, saying troupe-run/troupe#278 is blocked by
  troupe-run/infrastructure#272, which is still open, to merge that first and then re-run the check

#### Scenario: The blocker is closed
- **WHEN** the same pull request's check is re-run after troupe-run/infrastructure#272 closes
- **THEN** the GitHub check doesn't fail under `blocked-by`

#### Scenario: Blocked in the same repository
- **WHEN** an infrastructure pull request closes #300, which is blocked by #299, which is open
- **THEN** the GitHub check fails under `blocked-by`, naming troupe-run/infrastructure#299

#### Scenario: The blocker is an Epic or a reopened Decision
- **WHEN** the blocker is an open issue of type Epic, or a Decision that was reopened
- **THEN** the GitHub check fails under `blocked-by`, as for any open blocker

#### Scenario: No blockers
- **WHEN** no issue the pull request closes is blocked by anything
- **THEN** the GitHub check doesn't fail under `blocked-by`

#### Scenario: A release pull request
- **WHEN** troupe's release pull request is checked, and its body, release-please's changelog, says "Fixes #5"
  about an issue blocked by an open one
- **THEN** the GitHub check doesn't fail under `blocked-by`: a release branch that passes the branch rule is exempt,
  as from `pr-closes-issue`, and its body isn't read

### Requirement: The merge queue re-checks blocked issues
In a merge group, the GitHub check SHALL read the pull request the group was built for, and judge its closed issues'
blockers as on the pull request, so a blocker opened or reopened after the pull request's own check fails the group.

#### Scenario: A blocker reopened after the pull request passed
- **WHEN** a pull request passed `blocked-by`, its closed issue's blocker is then reopened, and the pull request is
  queued
- **THEN** the merge group's check fails under `blocked-by`, and the pull request leaves the queue unmerged

#### Scenario: Troupe's release pull request in the queue
- **WHEN** a merge group is built for troupe's release pull request, whose own branch is
  `release-please--branches--main` in troupe-run/troupe, and its changelog says "resolve #12" about a blocked issue
- **THEN** the merge group's check doesn't fail under `blocked-by`, as the pull request's own check didn't

#### Scenario: The merge group's pull request can't be found
- **WHEN** a merge group's branch name doesn't give a pull request number
- **THEN** the GitHub check fails under `blocked-by`, saying it couldn't tell which pull request the group is for

### Requirement: An unreadable dependency fails the blocked-by check
When an issue the pull request closes, its blocked-by list, or a blocker's state can't be read, the GitHub check SHALL
fail under `blocked-by`. The message SHALL name what couldn't be read, and SHALL say to re-run the check. It SHALL
never treat the issue as not blocked.

#### Scenario: The API refuses
- **WHEN** reading troupe-run/troupe#278's blocked-by list returns 403
- **THEN** the GitHub check fails under `blocked-by`, naming troupe-run/troupe#278 and the status, and says to re-run
  the check and tell the owner if it fails again

#### Scenario: A closed issue that doesn't exist
- **WHEN** a pull request's description says `Closes #99999`, and no such issue exists
- **THEN** the GitHub check fails under `blocked-by`, saying troupe-run/<repository>#99999 couldn't be read

### Requirement: A merge group is re-checked as main is
For a merge group, the GitHub check SHALL judge the commits between the group's base on `main` and its head, as it
judges a push to `main`: commit messages, schema commit types, archived tasks, delivered files, strict OpenSpec
validation of every main spec and active change, and troupe's capability labels. The branch and description rules
SHALL NOT apply: each pull request in the group passed them.

#### Scenario: A queued pull request whose branch has a change
- **WHEN** a pull request from a branch with a matching OpenSpec change joins the merge queue, and its commits pass
  the git-level rules
- **THEN** the `guard` check passes on the queue's commit, although the queue's `gh-readonly-queue/main/...` branch
  matches no change

#### Scenario: A combination that fails strict validation
- **WHEN** two queued pull requests each pass alone, but together leave a main spec failing strict validation
- **THEN** the `guard` check fails under `openspec-strict` on the second one's queue commit, naming that spec

#### Scenario: A merge group the check can't read
- **WHEN** the check runs for a merge group whose event payload has no base or head commit
- **THEN** the check fails, naming the merge group, and says to re-run it and, if it fails again, to tell the owner

### Requirement: A merge queue's branch push isn't judged as a branch
A push to a merge queue's branch (`gh-readonly-queue/<base>/...`) SHALL NOT start the `guard` check: it is the one
push that "The rules are re-checked on GitHub" doesn't reach. Its commits are judged on the merge group instead, so
the check can't fail them for having no matching change.

#### Scenario: The queue creates its branch
- **WHEN** the merge queue pushes its `gh-readonly-queue/main/pr-<n>-<sha>` branch
- **THEN** no `guard` run starts for that push, and the merge group's own `guard` run reports on the commit

### Requirement: The workflow says what a bypass merge needs first
The workflow docs SHALL say that a bypass merge skips the merge queue's run, so before the owner bypasses the queue
for a pull request, its worker rebases it onto `main`, runs the full check on that head, and CI passes on that head.
A worker asking the owner for a bypass SHALL say that all three are done.

#### Scenario: A worker asks for a bypass
- **WHEN** a worker's pull request is to be merged by the owner bypassing the merge queue
- **THEN** the docs have already told it to rebase onto the current `main`, run the full check, and wait for CI to
  pass on that head before asking

#### Scenario: CI hasn't passed on the rebased head
- **WHEN** the worker has rebased and pushed, but CI on the new head is still running or failed
- **THEN** the docs say the pull request isn't ready for a bypass, since the queue's run that would have caught it is
  skipped

### Requirement: The workflow says how to wait on a branch with an older guard
The workflow docs SHALL say that a session waits for a pull request's events with `gh event listen` rather than
polling, that the guard runs from the worktree's own `scripts/guard.py`, so a branch from before the change that
allows `gh event listen` (infrastructure 63161f75; troupe's delivery cfffcde9) refuses it, and that on such a branch the
session polls instead, every 60 to 90 seconds, and doesn't rebase only to get the newer guard.

#### Scenario: The guard refuses gh event listen on an old branch
- **WHEN** a worker's branch predates the guard change and the guard refuses `gh event listen`
- **THEN** the docs tell it to poll at 60 to 90 seconds rather than rebase for this alone, and the refusal isn't a
  reason to ask the owner

### Requirement: The workflow links to the flake hunt's limits
The workflow docs SHALL say, where they describe the full-check slot, that a flaky-test hunt in troupe runs only with
`scripts/flake_hunt.py`, under that slot, and SHALL link to troupe's `contributing/flake-hunt.md` for its limits
(`--load` of 2, never more than 4, one hunt at a time, no load made by hand). The limits themselves SHALL be stated in
one place, troupe's doc.

#### Scenario: A worker wants to hunt a flaky test
- **WHEN** a worker in troupe needs to reproduce a flake under load
- **THEN** the workflow docs point it to the flake hunt and its limits, and the limits it reads there are the only copy

### Requirement: In infrastructure, nothing is pushed after the owner approves a pull request's plan
The workflow docs SHALL say that in this repository, once the owner has approved a pull request's plan, its worker
pushes nothing more to it, since each push asks for a new approval. They SHALL say what comes first (archive, the
full check, every task's evidence), how to get a plan as evidence without pushing, and what a late nit gets instead.

#### Scenario: A nit after the approval
- **WHEN** Claude's review posts a nit after the owner approved the pull request's plan
- **THEN** the docs tell the worker to reply on the thread naming a follow-up issue, open that issue on the board, and
  push nothing

#### Scenario: A task needs a plan as evidence
- **WHEN** a task's evidence is a plan and the worker can't run one locally
- **THEN** the docs tell it to ask the owner to run `uv run scripts/tofu.py plan` in its worktree, rather than push and
  use CI's plan

#### Scenario: Ready with evidence missing
- **WHEN** a worker is about to mark a pull request ready whose plan will wait for the owner
- **THEN** the docs have already told it to archive, run the full check and record all evidence first

### Requirement: A probe pull request is marked ready at once and never merged
`docs/pull-requests.md` SHALL describe a probe pull request: one that runs diagnostics in a governed
repository's own CI to reproduce a failure a local machine can't. It SHALL say the owner opens it, from a branch with
its own OpenSpec change, with a description that says never to merge and closes no issue; that it's marked ready at
once, its one exception to review-before-ready; and that the agent closes it unmerged and deletes its branch.

#### Scenario: A failure only CI's Windows legs show
- **WHEN** a session needs a test repeated with diagnostics on an OS it can't run locally
- **THEN** the workflow docs name the probe pull request as the route, with troupe-run/troupe#782 as the example

#### Scenario: The probe is marked ready before its review is clean
- **WHEN** an agent marks a probe pull request ready while its review still has findings open
- **THEN** the workflow docs allow it, and the probe's `guard` check still fails on `pr-closes-issue`, so it can't
  merge or qualify for auto-merge

#### Scenario: The run has been read
- **WHEN** the probe's run has been read and what it showed is recorded in the change it serves
- **THEN** the agent closes it unmerged and deletes its branch, and nothing from it lands on `main`

#### Scenario: Any other pull request
- **WHEN** a pull request isn't a probe the owner opened
- **THEN** closing it and deleting its branch stay the owner's

### Requirement: A change is archived in its last implementation commit
`docs/pull-requests.md`, this repository's CLAUDE.md and `openspec/config.yaml`'s context SHALL say that,
once the review of the last push leaves nothing open, the change is archived into the last implementation commit
(amended, not a commit of its own) and lease-pushed before the pull request is marked ready. A finding on that push
SHALL be fixed in the commit it belongs to, leaving the archive in place.

#### Scenario: The review is clean
- **WHEN** the review of a draft's last push leaves no must-fix or decision open, following the workflow docs
- **THEN** the agent archives the change, amends the archive into the last commit, lease-pushes it, and marks the
  pull request ready once the review of that push is clean

#### Scenario: The archive push draws a finding
- **WHEN** the review of the push carrying the archive raises a must-fix in a file an earlier commit changed
- **THEN** the docs say to fold the fix into that commit, and the archive stays in the last commit

#### Scenario: The guard accepts the archive in the last commit
- **WHEN** a commit on branch `x` both changes code and moves the change `x`, every task ticked, into
  `openspec/changes/archive/`
- **THEN** no guard rule refuses it for holding both
