# pr-review-reading Specification

## Purpose

How the review keeps reading what a session left unread, in that session's own job and on a re-run, so that a
large pull request's source and test files are read in full without a fresh push or the owner's bypass. The review
itself, and how its reading is split and judged, are in the pr-review spec.

## Requirements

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
