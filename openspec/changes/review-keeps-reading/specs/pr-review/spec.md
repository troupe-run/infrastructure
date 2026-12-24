## MODIFIED Requirements

### Requirement: Source and test files are split into parts, each read by its own session
Before any session starts, a review run SHALL split the changed source and test files into parts of at most a declared
number of Reads, keeping each file's targets in one part and files of one folder together, up to a declared number of
parts. Each part SHALL be reviewed by its own session. The first session, the lead, SHALL also carry the prose and the
whole-pull-request checks. A pull request whose source and test files fit in one part SHALL get one session.

#### Scenario: A small pull request
- **WHEN** a pull request changes three Python files and a Markdown file, needing 8 Reads
- **THEN** one session reviews it, reading the three files and the Markdown file, and doing every check

#### Scenario: A runner pull request
- **WHEN** a pull request's source and test files need three times the declared Reads per part
- **THEN** four sessions run: the lead with the prose and the checks, and three parts that together hold every source
  and test file once

#### Scenario: More than the parts allow
- **WHEN** a pull request's source and test files need more Reads than the declared parts times the Reads per part
- **THEN** the lead and the declared number of parts run, each part larger than the declared Reads, and no file is
  left off

#### Scenario: A lead that gives up its code, as on troupe#908
- **WHEN** a pull request's 192 source and test files need more Reads than one part holds, and it changes 66 prose
  files
- **THEN** the lead's list holds the 66 prose files and no source or test file, and three parts hold the 192

#### Scenario: Nothing but prose and data
- **WHEN** a pull request changes only Markdown, files under `openspec/` and fixtures
- **THEN** one session reviews it, with the prose to read and no source or test file

#### Scenario: A newer push
- **WHEN** a member pushes while a review's parts are running
- **THEN** every session of the earlier review that shares a part number with the new review is cancelled

### Requirement: A coverage failure names the owner's route past it
When `claude review completed` fails for what the review read, its message SHALL name the re-run first, saying that
the re-run reads only the source and test files still unread. It SHALL then name the owner's route: reviewing the pull
request by hand and merging it with `gh pr merge <n> -R <repository> --rebase --admin`. It SHALL fill in the pull
request's number and repository only from valid values, and SHALL say auto-merge stays blocked on the failed check
until then.

#### Scenario: infrastructure#602's coverage failure
- **WHEN** the review of infrastructure#602's head left source files unread, and the check fails
- **THEN** its message names `gh run rerun <id>` with the run's ID, says the re-run reads only what's still unread,
  and names `gh pr merge 602 -R troupe-run/infrastructure --rebase --admin` as the owner's route after reviewing by
  hand, saying auto-merge stays blocked until then

#### Scenario: Coverage that couldn't be measured
- **WHEN** the check fails because coverage is unknown
- **THEN** its message names the same route

#### Scenario: The pull request's number or repository can't be read
- **WHEN** the check fails for coverage and the run's pull request number or repository is missing or malformed
- **THEN** the message names the command with `<n>` or `troupe-run/<repo>` in its place, never a guessed value

#### Scenario: A review that didn't complete
- **WHEN** the check fails because a job of the review didn't complete
- **THEN** its message names the re-run only, not the owner's route

## ADDED Requirements

### Requirement: A split review's lead holds no source or test file
When a pull request's source and test files need more than one part, the lead SHALL hold none of them: its list SHALL
be the prose, and the parts after it SHALL hold every source and test file. The declared number of parts SHALL count
only those parts. When they fit one part, the lead SHALL read them as well.

#### Scenario: Code that fits one part
- **WHEN** a pull request's source and test files need 60 Reads, and it changes two Markdown files
- **THEN** one session reads all of them and does every check

#### Scenario: Code past one part
- **WHEN** a pull request's source and test files need 250 Reads
- **THEN** the lead reads only the prose and does the checks, and three parts after it read the source and test files

### Requirement: A session that stops early keeps reading in its own job
After Claude's pass, a session's job SHALL measure what it read, from the action's record of its tool calls. If a
source or test file on its list isn't read in full, the job SHALL start another pass over only those files, told an
earlier pass left them unread. It SHALL start at most two more passes, and no third if the second read nothing new of
its list. The passes' reads SHALL count together as the session's, and their answers SHALL make its one summary.

#### Scenario: A lead that stops after 20 turns, as on troupe#908
- **WHEN** a session's first pass reads 2 of the 63 source and test files on its list, then ends by itself
- **THEN** a second pass in the same job gets the 61 it left, and the follow-up round after the parts gets only what
  the passes together left

#### Scenario: A session that reads its whole list
- **WHEN** a session's first pass reads every source and test file on its list in full
- **THEN** no further pass starts, and the session costs what it does today

#### Scenario: A pass that reads nothing new
- **WHEN** a session's second pass reads none of the files the first left
- **THEN** no third pass starts, and the follow-up rounds take the files

#### Scenario: Prose left by a pass
- **WHEN** the lead's first pass reads its source and test files but leaves a Markdown file unread
- **THEN** no further pass starts, and the check warns about the Markdown file as before

### Requirement: A later pass has its own token and stays the lead's when it is one
Each later pass SHALL use a review-App token minted for it, with the same inputs as pass 1's, and SHALL read the
review conversations again with it. An unsplit review's lead's later pass SHALL keep role `lead`, with the prose on its
list still unread as well as the code, and SHALL do checks 2 to 5 again. A part's later pass SHALL be a `follow-up`.

#### Scenario: A pass that starts after the first token's hour
- **WHEN** pass 1 runs 45 minutes and pass 2 starts after the first token expired
- **THEN** pass 2 posts and reads with its own token, minted just before it

#### Scenario: An unsplit lead that stops early
- **WHEN** a lead holding 9 source files and 3 Markdown files reads 3 of the source files and 1 Markdown file, then
  stops
- **THEN** its second pass is the lead, gets the 6 source files and 2 Markdown files left, and does checks 2 to 5
  again

#### Scenario: What the passes don't measure
- **WHEN** a lead reads every file on its list but doesn't check the issue's "Done when"
- **THEN** no pass starts, and the check passes, since checks 2 to 5 aren't measured

### Requirement: Another pass sees the pull request's restored files
Before another pass starts, the job SHALL put each path the action restores from the base back as the merge commit has
it, so that the action again keeps the pull request's copies under `.claude-pr/`. It SHALL run none of the pull
request's code to do so.

#### Scenario: A restored path the pull request changes
- **WHEN** the pull request changes `CLAUDE.md`, and a session's second pass starts
- **THEN** the pass finds the pull request's `CLAUDE.md` under `.claude-pr/`, as the first pass did, and never the
  base's copy

#### Scenario: A restored path the pull request deletes
- **WHEN** the pull request deletes `.ripgreprc`, and a session's second pass starts
- **THEN** the pass finds no `.ripgreprc` under `.claude-pr/`, as the first pass didn't

### Requirement: A re-run reads only what the earlier attempts left
Each job that gathers what the review's sessions read SHALL save the union of their measured reads in the actions
cache, keyed by the run, its attempt and the job. On a re-run, the plan job SHALL restore the newest entry of the same
run's earlier attempts, and an accepted entry's reads SHALL count as read. The parts SHALL get only the source and test
files still not read in full, and the lead SHALL always run.

#### Scenario: troupe#908's first attempt, re-run
- **WHEN** an attempt ends with one of 192 source and test files read only in part, and the owner re-runs the run
- **THEN** the re-run's lead does its checks, one session reads that file, and the check passes if it's read in full

#### Scenario: Everything already read
- **WHEN** a re-run's restored entry shows every source and test file read in full
- **THEN** the lead runs alone, and the check judges the carried reads with the lead's

#### Scenario: An attempt that stopped before its report
- **WHEN** an attempt's report job never ran, but its first follow-up planner saved an entry
- **THEN** the next attempt restores that entry, which holds what that attempt and the ones before it read

#### Scenario: A new push
- **WHEN** a member pushes after a coverage failure
- **THEN** the new run restores nothing from the earlier run, and its review reads everything

### Requirement: Carried reads are accepted only for the same commit and file list
A saved entry SHALL name the run's merge commit and a digest of its changed-file list. The plan SHALL accept a
restored entry only if both match this attempt's and every path and line it names is one this attempt lists;
otherwise it SHALL count for nothing and say so. Only the review's own steps SHALL write entries, in jobs that don't
run Claude or check out the pull request, with no new token or permission.

#### Scenario: An entry from another commit
- **WHEN** a restored entry names a merge commit other than this run's
- **THEN** the plan ignores it, says so in its log, and every source and test file is read as on a first attempt

#### Scenario: An entry whose file list differs
- **WHEN** a restored entry's digest doesn't match this attempt's changed-file list, or it names a path or line this
  attempt doesn't list
- **THEN** the plan ignores it, and every source and test file is read as on a first attempt

#### Scenario: The workflow's permissions
- **WHEN** a change gives a job that saves an entry a checkout of the pull request, or a Claude step
- **THEN** `scripts/check.py` fails, naming the job
