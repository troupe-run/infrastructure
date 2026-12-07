## MODIFIED Requirements

### Requirement: A release branch passes the branch rule where GitHub reserves its name
The GitHub check SHALL exempt a branch from the branch-change rule when its name starts with `release-please--` and
it lives in a repository (a pull request's head repository) whose ruleset lets only the release App create or update
those branches. Who authored its commits SHALL NOT matter. Elsewhere, or with no repository named, no branch SHALL be
exempt. Every other rule SHALL still apply.

#### Scenario: A release pull request
- **WHEN** a push or pull request in `troupe-run/troupe` is checked for `release-please--branches--main`, whose only
  commit is `chore: release main`
- **THEN** the GitHub check passes

#### Scenario: A release branch in troupe, whoever authored it
- **WHEN** `release-please--branches--main` in `troupe-run/troupe` adds a conventional commit authored by someone other
  than the release App's bot account
- **THEN** the GitHub check doesn't fail on the branch-change rule

#### Scenario: A release pull request in claude-plugins
- **WHEN** a push or pull request in `troupe-run/claude-plugins` is checked for `release-please--branches--main`, whose
  only commit is `chore: release main`
- **THEN** the GitHub check passes

#### Scenario: A release branch from a fork into claude-plugins
- **WHEN** a pull request into `troupe-run/claude-plugins` comes from a fork's `release-please--branches--main`
- **THEN** the GitHub check fails on the branch-change rule

#### Scenario: A release branch in a repository without the release ruleset
- **WHEN** a push to `troupe-run/infrastructure` is checked for `release-please--branches--main`
- **THEN** the GitHub check fails on the branch-change rule

#### Scenario: A release branch from a fork
- **WHEN** a pull request into `troupe-run/troupe` comes from a fork's `release-please--branches--main`
- **THEN** the GitHub check fails on the branch-change rule

#### Scenario: A check that can't name its repository
- **WHEN** the check is run without a repository, and `release-please--branches--main` is checked
- **THEN** the check fails on the branch-change rule

#### Scenario: A pull request whose head repository can't be read
- **WHEN** a pull request's event payload holds a head repository that isn't an object with a name
- **THEN** the GitHub check fails, saying it couldn't read the pull request's head repository and to re-run it

#### Scenario: The release App's commits on another branch
- **WHEN** a branch in `troupe-run/troupe` whose name doesn't start with `release-please--` and has no matching
  OpenSpec change carries only commits authored by the release App's bot account
- **THEN** the GitHub check fails on the branch-change rule

#### Scenario: A release commit with a non-conventional message
- **WHEN** the release branch in `troupe-run/troupe` adds a commit whose message isn't a Conventional Commit
- **THEN** the GitHub check fails on the commit-message rule and names the commit

#### Scenario: A release branch that changes a delivered file
- **WHEN** the release branch in `troupe-run/troupe` adds a commit, not made by the infrastructure App, that changes a
  delivered file
- **THEN** the GitHub check fails on the delivered-file rule

#### Scenario: The release branch after main moves on
- **WHEN** release-please rebuilds its branch in `troupe-run/troupe` on a newer `main` and force-pushes it
- **THEN** the GitHub check passes
