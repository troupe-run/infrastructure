# Design

## Context

See proposal.md, "Why", for the evidence. The review (`.github/workflows/claude-review.yml`) runs in this order:

1. **The plan job** lists every changed file with its kind and targets (`files.json`). It packs the source and test
   files into at most `MAX_PARTS` (3) parts of `PART_READS` (100) Reads, and gives part 1 the prose
   (`round-1.json`).
2. **Each session job** checks that list against its matrix digests, writes `.review-diff/session.json`, and runs
   `claude-code-action` once. Then it measures what Claude's Read calls returned, from the action's execution file,
   into `coverage-<round>-<part>.json`, and keeps its structured answer in `answer-<round>-<part>.json`.
3. **The follow-up planners** (`follow-1`, `follow-2`) gather every record and plan a round over the source and test
   files still unread. **The report job** gathers with the same script, byte for byte (pinned by one hash), then
   resolves and reports.
4. **`claude review completed`** judges the gathered result.

Three facts constrain this design:

- **A re-run replaces artifacts.** A full re-run repeats every job, and each job's artifact replaces the earlier
  attempt's under the same name. On run 51509179959, only attempt 2's artifacts are left. So nothing carries over
  between attempts unless it's kept somewhere else.
- **The action restores paths from the base on every invocation.** On each invocation, `restoreConfigFromBase` first
  clears `.claude-pr/`. It then snapshots whatever is at each path in `SENSITIVE_PATHS` into `.claude-pr/`, and
  restores those paths from the base. A second invocation in the same job would therefore snapshot the base's copies
  as if they were the pull request's.
- **Three files are near their size ceilings.** `claude-review.yml` is 130,451 bytes against its 136,192 ceiling.
  `scripts/tests/test_claude_review_workflow.py` is 192,541 against 195,584. `docs/development-workflow.md` is 74,681
  against 74,752.

## Goals / Non-Goals

**Goals:**
- A session that stops early is caught in its own job, before the follow-up rounds.
- On a split review, the lead doesn't hold code, since in every attempt measured it gave the code up.
- A re-run can only add coverage. It never throws away what the attempt before it read.
- Every repository the workflow is delivered to gets this by the same delivery.

**Non-Goals:**
- More follow-up rounds, or a larger part cap.
- Changing what the check requires. Source and test files must still be read in full, and prose is still a warning.
- Carrying reads across pushes. A new push makes a new run with a new merge commit, and is reviewed whole.
- #634 (the mutation budget report) and #666 (`AGENTS.md` in `RESTORED`).

## Decisions

**D1. The lead gives up its code only when the review is split** (owner, 2026-12-24: Q1 A, refined by Q3 A). The plan
packs the source and test files still to read as today.

- **If they fit one part,** part 1 holds them and the prose, and that single session does everything. The passes (D2)
  catch it if it stops early.
- **If they need more than one part,** the lead is part 1 with the prose only. The code parts are numbered 2 to n+1,
  and `of` counts the lead.

`MAX_PARTS` still bounds the code parts, so a large pull request runs at most four sessions in round 1. The lead's
turn limit comes from its own Reads (the prose), as each session's does.

The prompt's role text says that the lead's list holds the prose, plus the source and test files when the pull
request isn't split.

Alternatives considered:
- Always separating the lead (Q3 B). Rejected by the owner: every pull request that changes code would pay for a
  second session.
- Lowering `PART_READS`. Rejected: the part sessions read their 35 to 141 Reads in full on #865 and #908. It was the
  lead that didn't.

**D2. Keep-reading passes in the session job** (owner, 2026-12-24, Q1 A). After pass 1's measure step, a new step,
"Choose what's left to read", runs:

- It reads this session's record against `session.json`'s list, as kept in `RUNNER_TEMP`, and finds the source and
  test files on the list that aren't read in full.
- If there are any, it rewrites `.review-diff/session.json` with `pass` and only those files, puts back the pull
  request's copies of the restored paths (D3), and outputs `more=true`. The role is `follow-up`, except for an
  unsplit review's lead (round 1, part 1, holding code and prose): see "The lead's later pass" below.
- Before pass 2, the job mints a new review-App token (`app-token-2`, the same inputs through a YAML alias) and reads
  the review conversations again with it. Pass 2 is the same action step, with the same `with:` through a YAML alias.
  Then the denial and measure steps run again through aliased `run:` scripts. Pass 3 has `app-token-3` likewise.
- Pass 3 runs only if files are still left and pass 2 read something new: a listed source or test line that pass 1's
  record lacked.

The rules for what a pass does:

- **Prose never starts a pass.** Unread prose stays a warning, as in the follow-up rounds.
- **Records merge.** Each measure step merges into the session's one `coverage-<round>-<part>.json`. `covered` is the
  union, and `searches` and `others` are appended. The status is `measured` while any pass was measured, so a pass
  whose execution file is missing only loses its own reads. The outcome is `success` if any pass succeeded, which
  keeps the dead-lead rule (it read nothing and failed).
- **Answers merge.** The keep-answer step merges into `answer-<round>-<part>.json`. The summaries are joined, each
  after its pass's heading, and `resolve` and `retier` are concatenated. Every file a pass reads is on the session's
  own list, so the report job's part check still holds.
- **Step timeouts.** Each pass gets its own step timeout (pass 1: 45 minutes, passes 2 and 3: 20 each), and the job
  timeout rises from 90 to 100 minutes. A pass that hangs then fails its own step, with `continue-on-error`, and
  never the job, so the record and answer are still uploaded.

- **Each pass has its own token** (review finding on #675). An installation token lasts an hour, and pass 1 may run
  45 minutes after the token step, so pass 2 or 3 could start with an expired token: the action uses `github_token`
  throughout, for `gh` and for posting inline comments. The action's `github_token` is
  `steps.app-token-3.outputs.token || steps.app-token-2.outputs.token || steps.app-token.outputs.token`, which is
  the newest token minted, so `with:` stays one alias. A later token has the same inputs: this repository only,
  contents read, pull requests write. Reading the conversations again also shows the pass its own earlier pass's
  findings, so it doesn't post them twice.
- **The lead's later pass** (coordinator, 2026-12-24, on #675's decision; it follows from Q1 and Q3). An unsplit
  review's lead holds every changed file and does checks 2 to 5 (the tasks, the issue's "Done when", the commit
  messages, the guides). If it stops early, its later pass keeps role `lead`, gets the prose on its list that's still
  unread as well as the code, and does checks 2 to 5 again. The prompt tells it so, and not to repost what an open
  conversation holds. A split review's lead holds prose only, so it never gets a pass, and a part's later pass is a
  `follow-up` over its code.
- **Checks 2 to 5 are still not measured.** The record shows which lines were read, not whether the lead checked
  the tasks, the issue, the commits or the guides. A pass still starts only for unread code, so a lead that read
  every file and skipped checks 2 to 5 gets no pass, and the follow-up rounds never do them either. That gap is
  named, not covered: `claude review completed` passing means the code was read in full, not that checks 2 to 5
  were done (docs/review-reading.md).

Alternatives considered:
- A lead's later pass as a `follow-up` (as first built), with the gap recorded. Rejected by the coordinator: an
  unsplit lead holds everything, so its later passes must still be the lead.
- A pass for the lead whenever pass 1 ended in few turns. Rejected: whether it did checks 2 to 5 can't be measured.
- More follow-up rounds as jobs (Q1 C). Rejected by the owner: each round adds runner start-ups and wall time.
- Resuming the same Claude session with `--resume`. Rejected: its context already holds a large pull request's
  reads, and a fresh pass with a short list is what the follow-ups do successfully.

**D3. The pull request's restored copies go back before another pass.** The new step deletes each path the action
restores. Then, where the merge commit tracks that path, it checks it out again with
`git checkout HEAD -- <path>`. The checkout is the merge commit, so this is exactly the state the first invocation
started from. The action's next invocation then snapshots the pull request's copies into `.claude-pr/` and restores
the base's, as before.

The step's list is the pinned action's whole `SENSITIVE_PATHS`, `AGENTS.md` included. It's a named constant with a
comment pointing at #666, which will make `RESTORED` agree with it.

No pull request code runs in this. git only writes files from the commit already checked out, and Claude starts only
after the action has restored the base's copies.

Alternative considered: moving `.claude-pr/` back into place. Rejected: the action records a link it won't follow as a
placeholder file, so moving it back wouldn't reproduce the checkout.

**D4. Carried reads across attempts** (owner, 2026-12-24, Q2 A).

**Saving.** The gather script, shared by `follow-1`, `follow-2` and the report job, also writes
`${RUNNER_TEMP}/carry/read.json`. The file holds:
- `sha`: the run's merge commit, `GITHUB_SHA`;
- `listed`: the digest of the changed-file list that the plan put into `files.json`;
- `covered`: each listed target's lines read, as ranges, from every accepted record including any carried one.

A step after it saves that folder with `actions/cache/save`, pinned to the same SHA as the restore already used in
`mutation.yml`. The key is `claude-review-read-<run_id>-<run_attempt>-<job>`. Each gathering job saves, so an attempt
that stops before its report still leaves what its earlier rounds read.

**Restoring.** On `run_attempt > 1`, the plan job runs `actions/cache/restore` with the restore-key prefix
`claude-review-read-<run_id>-`, which takes the newest entry. An entry from attempt k already includes what attempt k
carried, so the newest is a superset of every earlier one.

**Accepting.** The plan step accepts the restored file only if all of these hold:
- it parses;
- its `sha` equals `GITHUB_SHA`;
- its `listed` equals this attempt's digest;
- every path is a target this attempt lists, and every line is within that target's line count.

Otherwise the plan ignores it, with a notice naming the reason, and plans as on a first attempt. An accepted file is
copied into the plan's artifact as `carried.json`. Then the plan packs:
- source and test files read in full by the carried reads leave every list;
- prose read in full leaves the lead's list;
- the lead always runs.

The gather script unions `carried.json`'s lines with the sessions' records, and names "an earlier attempt" in the
summary's sessions line.

**The digest.** `listed` is the SHA-256 of `files.json`'s file list without the `part` field each entry gains from
packing. Packing differs between attempts, but the changed files and their targets don't. The plan writes the digest
into `files.json` as `listed`, so the gather script copies it rather than computing it again.

**Who can write.**

- **Which workflow runs.** A `pull_request` run, from a branch in the repository or from a fork alike, runs the
  workflow file and its inline scripts as the merge commit (`refs/pull/<n>/merge`) has them, so the pull request's own
  copy. "The pull request's code never runs" holds for the code under review: no step executes the checkout, and
  Claude's tools can't. It doesn't hold for the workflow file itself. That's true of every required check from a
  workflow today, not only this one: a pull request that rewrites `claude-review.yml` can make `claude review
  completed` pass with no cache at all.
- **What fences a changed workflow.** `auto-merge.toml`'s `[defaults] protected` holds `.github/**` in every governed
  repository, so a pull request that changes the workflow, its measure step included, is never queued without the
  owner, who reviews it. The receiving repositories' guard also refuses a change to a delivered file. Pull requests
  are opened by members, and the owner's review is the gate, as `openspec/config.yaml` says: GitHub checks aren't
  designed against forgery by the owner's own login.
- **Who writes entries.** With the workflow as written, only the gather step's output is saved. It's saved in jobs
  that check out nothing, by an action step, the only kind of step that gets `ACTIONS_RUNTIME_TOKEN`. Claude never
  runs in those jobs.
- **Why a forged entry can't make a later run skip files.** Entries live in `refs/pull/<n>/merge`'s scope, which no
  other pull request can read or write, and no run on `main` reads. The plan restores only on a re-run, and only keys
  with this run's id. It accepts an entry only if it names this run's merge commit, which GitHub makes for each push,
  and so no earlier run can know it in advance. So a changed workflow can forge only its own run's re-runs, whose
  workflow it already is. Once a push reverts the change, the new run's merge commit matches no forged entry.
- **Forks and bots.** The gate skips a fork's or a bot's pull request (Dependabot's included), so none of the jobs
  that save run. A fork whose pull request rewrites the gate runs with no secrets and a read-only token. It could
  write entries in its own pull request's scope, under the bounds above: it can't reach another ref. The merge App
  never queues a fork's branch (`scripts/auto_merge.py`), so its merge is the owner's.

Alternatives considered:
- A fresh full re-run (Q2 B). Rejected by the owner.
- A label that starts a "read the rest" run (Q2 C). Rejected: it needs a new trigger and gate.
- Fetching an earlier attempt's artifacts. Not possible: a re-run replaces them (Context).

**D5. The report job's gather is an alias.** Its script is byte-identical to `follow-1`'s, and the tests pin both with
`GATHER_SHA256`, so `run: *gather` replaces about 11 KB of copy. That makes room for D2 to D4 under the ceiling, which
isn't raised. New tests go in new files. The review's reading section of `docs/development-workflow.md` moves to
`docs/review-reading.md`, linked from where it was.

**D6. The failure message and the docs say what a re-run does.** The coverage branch of `claude review completed`
says to "re-run this run with `gh run rerun <id>`: it reads only the source and test files still unread", before the
owner's route. The moved section says that a re-run repeats every job, but its sessions get only what earlier attempts
left, and that a new push reads everything.

## Risks / Trade-offs

- [Invoking the action twice in a job is new] → The pull request's own review run exercises it whenever a pass is
  needed. A test runs the put-back step's script on a repository with a changed and an added restored path. The
  delivery preview runs each target's checks with the new file in place.
- [A pass costs a session's turns] → A pass starts only when source or test files are left, and the third only after
  progress. On a pull request read in full the first time, nothing changes.
- [Four sessions on a large pull request] → This is the owner's choice (Q3 A). The lead's turn limit is its prose's.
- [A cache entry evicted or past its 7 days] → The plan finds nothing and reads everything. That's slower, but never
  wrong.
- [The digest computed differently by two scripts] → Only the plan computes it, and a test feeds the gather script's
  saved `listed` back to the plan's check.

## Migration Plan

Merging changes infrastructure's own review at once, since a pull request event runs the merge commit's workflow.
troupe, website and claude-plugins get the new file by the next guard delivery, which the owner approves after each
target's delivery preview passes. Rollback is reverting the commit, and delivering again.
