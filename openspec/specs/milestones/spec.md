# milestones Specification

## Purpose
Gives every managed repository the same release milestones, declared once, so an issue in any repository can be filed
under the release it serves and the roadmap board groups them together.

## Requirements

### Requirement: Every listed repository has the same release milestones
The release milestones SHALL be declared once, each with a title, a description and an open or closed state, together
with the repositories that get them. Every listed repository SHALL have every declared milestone, with the same title,
description and state.

#### Scenario: A repository without the milestones
- **WHEN** a plan runs for a listed repository that has none of the declared milestones on GitHub
- **THEN** the plan shows each declared milestone being created there, with the declared title, description and state

#### Scenario: A milestone renamed by hand
- **WHEN** someone renames a declared milestone in one repository on GitHub
- **THEN** the next plan shows the title changing back, and every issue in that milestone stays in it

#### Scenario: A declared title changes
- **WHEN** a pull request changes a declared milestone's title and a plan runs
- **THEN** the plan shows that milestone renamed in place in every listed repository, with nothing destroyed

#### Scenario: A declared description changes
- **WHEN** a pull request changes a declared milestone's description and a plan runs
- **THEN** the plan shows that milestone's description changed in place in every listed repository, with nothing
  destroyed, and every issue in it stays in it

#### Scenario: A milestone is added
- **WHEN** a pull request declares a new milestone and a plan runs
- **THEN** the plan shows it created in every listed repository, and no other milestone changes

### Requirement: The milestones go to every managed repository
The repositories that get the milestones SHALL be exactly the managed repositories whose `main` is protected, and
`scripts/check.py` SHALL fail when the two differ, naming each repository that is in one and not the other.

#### Scenario: A new managed repository
- **WHEN** a managed repository with a ruleset on `main` is added and the milestone repository list isn't updated
- **THEN** `scripts/check.py` fails, naming the repository and the file to add it to

#### Scenario: A repository that isn't protected yet
- **WHEN** a managed repository has no ruleset on `main` and the milestone repository list names it
- **THEN** `scripts/check.py` fails, naming the repository

### Requirement: The milestone declaration is well formed
`scripts/check.py` SHALL fail when two declared milestones share a key or a title, or when a declared state is
anything but `open` or `closed`, naming the milestone and what's wrong. It SHALL also fail when an interim title isn't
a non-empty string, or is the same as any declared title or any other interim title. It SHALL also fail when a
description has a straight apostrophe (`'`) or a straight double quote (`"`), naming the milestone and the typographic
characters to use instead.

#### Scenario: A duplicate title
- **WHEN** two declared milestones are both titled `0.2.0`
- **THEN** `scripts/check.py` fails, naming `0.2.0` and saying it's declared twice

#### Scenario: An unknown state
- **WHEN** a declared milestone's state is `done`
- **THEN** `scripts/check.py` fails, naming the milestone, the value and the valid states

#### Scenario: An interim title that's a declared title
- **WHEN** a declared milestone's interim title is `0.3.0`, and another milestone is titled `0.3.0`
- **THEN** `scripts/check.py` fails, naming the milestone and `0.3.0`, and saying an interim title must be a title no
  milestone has

#### Scenario: An empty interim title
- **WHEN** a declared milestone's interim title is an empty string
- **THEN** `scripts/check.py` fails, naming the milestone and saying an interim title must be a non-empty string

#### Scenario: A straight apostrophe in a description
- **WHEN** a declared milestone's description is "an actor that can't decide"
- **THEN** `scripts/check.py` fails, naming the milestone and saying to use ’ for an apostrophe

#### Scenario: A straight double quote in a description
- **WHEN** a declared milestone's description has `"` around a word
- **THEN** `scripts/check.py` fails, naming the milestone and saying to use “ and ” for double quotes

#### Scenario: Typographic quotes in a description
- **WHEN** every declared description uses ’, ‘, “ and ” and no straight quote
- **THEN** `scripts/check.py` reports no problem with the descriptions

### Requirement: The milestone declaration is one troupe.run can build from
`scripts/check.py` SHALL fail on everything troupe.run's build refuses in `tofu/milestones.json`: a top level
that isn't an object with a `milestones` array, a milestone that isn't an object, a title that isn't
`MAJOR.MINOR.PATCH` (ASCII digits, no leading zeros, no `v`), and a description that isn't a string with something
in it besides whitespace. Each failure SHALL name the milestone, by its title when that's a valid version and by its
position otherwise, and say how to fix it.

#### Scenario: No milestones array
- **WHEN** `tofu/milestones.json` is a JSON array, or an object whose `milestones` is missing or isn't an array
- **THEN** `scripts/check.py` fails, saying the file needs a `milestones` array

#### Scenario: A milestone that isn't an object
- **WHEN** the third entry in `milestones` is a string
- **THEN** `scripts/check.py` fails, naming milestone 3 and saying each milestone must be an object

#### Scenario: A title that isn't a version
- **WHEN** a declared milestone is titled `v0.3.0`, `0.3`, `0.03.0` or `0.3.0 ` (with a trailing space)
- **THEN** `scripts/check.py` fails, naming the milestone by its position, showing the title, and saying to title it
  `MAJOR.MINOR.PATCH` with no leading zeros or `v`, as in `0.3.0`

#### Scenario: A title that isn't a string
- **WHEN** the second milestone's title is the number `3`, or the milestone has no title
- **THEN** `scripts/check.py` fails, naming milestone 2 and saying its title must be `MAJOR.MINOR.PATCH`

#### Scenario: An empty description
- **WHEN** a declared milestone's description is empty, only whitespace, not a string, or missing
- **THEN** `scripts/check.py` fails, naming the milestone and saying to describe what it adds for a user

#### Scenario: Today's declaration
- **WHEN** `scripts/check.py` runs on the `tofu/milestones.json` that troupe.run builds from today
- **THEN** it reports no problem with the declaration

### Requirement: A milestone can carry an interim title
A declared milestone MAY have an interim title. While it's declared, every listed repository SHALL give that milestone
the interim title on GitHub instead of its title. Its title SHALL stay the release's version. Removing the interim title
SHALL rename the milestone to its title in place.

#### Scenario: Titles that swap
- **WHEN** a pull request swaps the titles of two declared milestones, gives each an interim title, and a plan runs
- **THEN** the plan shows each renamed in place to its interim title, the apply succeeds, and every issue stays in its
  milestone

#### Scenario: The interim titles are removed
- **WHEN** a later pull request removes those interim titles and a plan runs
- **THEN** the plan shows each milestone renamed in place to its declared title, with nothing destroyed, and it
  applies

#### Scenario: A swap without interim titles
- **WHEN** two declared milestones' titles are swapped in one pull request without interim titles, and it's applied
- **THEN** GitHub refuses the rename, because the title is already in use in that repository

### Requirement: An apply never deletes a milestone
No apply SHALL delete a declared milestone, because deleting one takes it off every issue it holds. A finished
release's milestone SHALL be closed instead, by changing its declared state.

#### Scenario: A milestone removed from the declaration
- **WHEN** a pull request removes a declared milestone and a plan runs
- **THEN** the plan fails without deleting anything, and the milestone stays on GitHub with its issues

#### Scenario: A release ships
- **WHEN** a pull request sets the `0.1.0` milestone's declared state to `closed` and a plan runs
- **THEN** the plan shows `0.1.0` closed in place in every listed repository, and its issues keep it

### Requirement: Adopted milestones keep their issues
A milestone that exists on GitHub before it's declared SHALL be imported, not created, so the issues it holds stay
in it. troupe's `alpha-0` SHALL be adopted as troupe's `0.1.0`.

#### Scenario: troupe's alpha-0
- **WHEN** the milestones are first planned
- **THEN** the plan shows troupe's milestone 1 imported and renamed from `alpha-0` to `0.1.0` in place, and the
  three issues in it stay in it

### Requirement: A milestone made by hand is reported
The out-of-band drift check SHALL report each milestone, open or closed, on a listed repository whose title isn't
declared, naming the repository, the title and where to declare it. A declared milestone's title and its interim
title SHALL both count as declared.

#### Scenario: A milestone made on GitHub
- **WHEN** someone creates a `someday` milestone on troupe-run/website on GitHub without declaring it
- **THEN** the drift check prints a difference naming `website`, `someday` and `tofu/milestones.json`, and exits 1

#### Scenario: Every milestone is declared
- **WHEN** every milestone on every listed repository is declared
- **THEN** the drift check reports no difference for milestones

#### Scenario: A milestone under its interim title
- **WHEN** a declared milestone has an interim title, and GitHub has that milestone under either its interim title or
  its title
- **THEN** the drift check reports no difference for it

### Requirement: A change to the milestones rebuilds troupe.run
A push to `main` that changes `tofu/milestones.json` SHALL dispatch troupe-run/website's `deploy.yml` on `main`, with
no inputs, so `/status/` shows the new release list once that deploy finishes. A push to `main` that doesn't change
the file, and any push to another branch, SHALL dispatch nothing. The sending job SHALL check out nothing, hold no
`GITHUB_TOKEN` permission, and use only the docs App's token (spec: docs-build-credentials).

#### Scenario: A milestone is re-described
- **WHEN** a pull request that changes a description in `tofu/milestones.json` merges to `main`
- **THEN** a website Deploy run starts on `main`, triggered by `workflow_dispatch`

#### Scenario: A push that doesn't touch the milestones
- **WHEN** a push to `main` changes other files only, such as the state commit after an apply
- **THEN** no website Deploy run is dispatched

#### Scenario: A branch that changes the milestones
- **WHEN** a push to a branch other than `main`, or a pull request, changes `tofu/milestones.json`
- **THEN** no website Deploy run is dispatched

#### Scenario: The notice is weakened
- **WHEN** a change makes the workflow run on another event or branch, gives its job a `GITHUB_TOKEN` permission or a
  checkout, drops its `docs` environment, widens the token it mints, or dispatches with inputs
- **THEN** `scripts/check.py` fails, naming what changed

### Requirement: A plan that closes a milestone lists the open issues with no milestone
When a plan changes a declared milestone from open to closed, the plan's comment on a pull request and the plan of
`main` shown for approval SHALL list every open issue with no milestone in each listed repository that has issues,
with its repository, number, title and link, and how many there are. A plan that closes no milestone SHALL list
nothing. The list SHALL NOT fail or block the plan by its length.

#### Scenario: A pull request closes a release
- **WHEN** a pull request sets `0.1.0`'s declared state to `closed` and its plan runs, while troupe has four open
  issues with no milestone and website has none
- **THEN** the plan's comment says `0.1.0` closes, lists troupe's four issues, says website and infrastructure have
  none, and says each one needs an outcome before the merge

#### Scenario: The plan of main
- **WHEN** that pull request merges and the plan of `main` runs
- **THEN** the run summary the owner approves from shows the same list, as it is at that moment

#### Scenario: A plan that closes nothing
- **WHEN** a pull request re-describes a milestone, or changes no milestone
- **THEN** its plan comment has no list of issues with no milestone

#### Scenario: A repository with issues off
- **WHEN** a plan closes a milestone, and `.github`, a listed repository, has issues turned off
- **THEN** the list leaves `.github` out and says why

#### Scenario: A pull request isn't an issue
- **WHEN** a listed repository has an open pull request with no milestone
- **THEN** the list leaves it out

### Requirement: The list of issues with no milestone is never silently short
When the issues of a listed repository can't be read, the step that makes the list SHALL fail, naming the repository,
and SHALL NOT show the list as if that repository had none. Every page of a repository's issues SHALL be read.

#### Scenario: A repository can't be read
- **WHEN** a plan closes a milestone and reading troupe's issues fails
- **THEN** the step fails naming troupe, and no comment says troupe has no issues with no milestone

#### Scenario: More than one page of issues
- **WHEN** a repository has 150 open issues with no milestone
- **THEN** the list shows all 150

### Requirement: The list of issues with no milestone is read with a token that can see issues
Both plan jobs SHALL read the list with a token minted from the troupe-run-infrastructure App, limited to the
milestone repositories and to reading issues and pull requests. They SHALL NOT read it with the job's `GITHUB_TOKEN`,
whose view of issues depends on its other permissions, and SHALL NOT give it a new permission for it.
`scripts/check.py` SHALL fail when either job reads the list with another token or one that can do more.

#### Scenario: A milestone-closing plan on a pull request
- **WHEN** a pull request closes a milestone while troupe has open issues with no milestone, and its plan runs
- **THEN** the plan's comment lists those issues under troupe, not "none"

#### Scenario: The step goes back to the job's token
- **WHEN** a change makes either job's "Issues with no milestone" step read with `${{ github.token }}`
- **THEN** `scripts/check.py` fails, naming the job and the token to use

#### Scenario: The token is widened
- **WHEN** a change gives the minted token another permission, or a repository that isn't a milestone repository
- **THEN** `scripts/check.py` fails, naming what was added

### Requirement: A list read with a token that can't see issues fails
For each repository with issues on, the step SHALL compare what it read with a count GitHub keeps whatever the
token can see, and SHALL fail, naming the repository, how many it read and how many GitHub counts, when it read
fewer. It SHALL NOT then show any list. This holds whichever token the step is given.

#### Scenario: A token that sees only pull requests
- **WHEN** a plan closes a milestone, and the token reading troupe sees its open pull requests but none of its 14
  open issues
- **THEN** the step fails naming troupe and both counts, and no comment says troupe has no issues with no milestone

#### Scenario: Every open issue and pull request is seen
- **WHEN** the step reads as many as GitHub counts in each repository
- **THEN** it lists the issues with no milestone as before, and doesn't fail
