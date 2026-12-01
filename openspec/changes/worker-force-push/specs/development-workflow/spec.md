## ADDED Requirements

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
guard identical to the one on `origin/main` SHALL grant it, and a person's own `deny` and `ask` rules SHALL still apply.

#### Scenario: A worker folds review fixes
- **WHEN** an agent runs the allowed lease push of its own pull request's branch, with the guard matching `origin/main`
- **THEN** the command runs without a prompt, in auto mode as well

#### Scenario: A force-push in a throwaway repository
- **WHEN** an agent force-pushes in `troupe-run/infra-probe-<anything>`
- **THEN** the guard allows it but doesn't grant it, and Claude Code decides as it does today

#### Scenario: A guard edited on a branch
- **WHEN** the running `scripts/guard.py` differs from the one on `origin/main`
- **THEN** the guard doesn't grant the lease push, and still refuses every other force-push

## MODIFIED Requirements

### Requirement: A grant is only for a plain gh command
The guard SHALL grant only a Bash command that is exactly one `gh` command, or exactly one allowed lease push (see "The
guard grants an agent's lease push of its own pull request's branch"), with no substitution, variable, redirection,
glob, chaining or environment prefix, and whose every file read is inside the repository or the system temp directory.

#### Scenario: A gh command combined with anything else
- **WHEN** an agent runs `gh pr ready 74 && rm -rf build`, `gh issue comment 1 --body "$(cat notes)"`, or
  `GH_TOKEN=x gh pr ready 74`
- **THEN** the guard doesn't grant it

#### Scenario: A lease push combined with anything else
- **WHEN** an agent runs the allowed lease push after `&&`, with its SHA from `$(git rev-parse ...)`, or with an
  environment prefix
- **THEN** the guard doesn't grant it, and judges each git command it runs as usual

#### Scenario: A body read from outside the repository
- **WHEN** an agent runs `gh issue comment 1 --body-file ~/.ssh/id_ed25519`
- **THEN** the guard doesn't grant it, so it can't skip auto mode's check for sending local data away

#### Scenario: Through PowerShell
- **WHEN** an agent runs `gh pr ready 74`, or the allowed lease push, through the PowerShell tool
- **THEN** the guard doesn't grant it

#### Scenario: An attachment from outside the repository
- **WHEN** an agent runs `gh issue comment 1 --body x --attach /etc/hosts`, or any granted command whose `--attach`
  could name a file outside the repository and the system temp directory, in any `<file>#<alt text>` reading `gh`
  might make of it
- **THEN** the guard doesn't grant it, as for `--body-file`

#### Scenario: An attachment from inside the repository
- **WHEN** an agent runs `gh pr comment 74 --body x --attach 'docs/shot.png#The new page'`
- **THEN** the guard may grant it, as for a `--body-file` inside the repository
