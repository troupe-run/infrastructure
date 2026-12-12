# Design

## Context

`mutation-pr.yml` runs on `opened`, `synchronize`, `reopened` and `ready_for_review`, in one concurrency group per pull
request with `cancel-in-progress: true`. Three jobs: `listed` (is the repository on `scripts/mutation.json`'s list?),
`mutate` (contents read, no secret: runs the pull request's merge under mutation and uploads `pr-report.json`) and
`comment` (pull requests write: checks out the base commit only, reads the report against a closed schema, and keeps
one comment, found by the marker `<!-- mutation-pr-report -->` on its first line and the `github-actions[bot]`
author). `scripts/mutation_pr.py` has `run` and `comment`. Both files are delivered with the guard's files to the
repositories the list names (troupe today).

The owner decided (2026-12-12, #553) that a pull request's changes are mutated once, when it's marked ready. The
issue leaves three things to settle here: what a later push does to the report, how to ask for a fresh run, and the
docs and spec.

## Goals / Non-Goals

**Goals:** one mutation run per ready pull request; a report that can't pass for current once the pull request has
moved on; a deliberate way to mutate again; the permission split unchanged.

**Non-goals:** making the report a required check or a gate; changing what is mutated or how (budget, targets,
containment); the guidance on whether workers wait for this report before calling a pull request ready to queue
(#553 names it as related; it's not a required check either way).

## Decisions

### D1. Which event does what

| Event | What runs |
|---|---|
| `opened` (not a draft), `ready_for_review` | `listed` → `mutate` → `comment`, as today |
| `labeled` with `mutate` | `unlabel` (takes the label off), alongside `listed` → `mutate` → `comment` |
| `synchronize`, `reopened` | `mark`: edits the existing comment; no mutation |
| `labeled` with any other label, `opened` as a draft | nothing (every job's `if` is false) |
| `labeled` with `mutate` on a draft or a closed pull request | `unlabel` only |

The gate (`listed`, which the rest need) runs when the pull request is open and not a draft, and the event is
`opened`, `ready_for_review` or `labeled` with `mutate`: a merged pull request's merge may be gone. `reopened` stops mutating: the owner closes and reopens a pull request after `main` moves
so CI tests the new merge, and that's exactly the repeated run the decision removes. Its head may have changed while
it was closed, so it's marked like a push.

### D2. Concurrency by role

The workflow-level group was per pull request, cancelling in progress. Kept as is, a push during a run would now
cancel the only mutation, and the push's run wouldn't mutate. So the group is keyed by role:

```yaml
group: mutation-pr-${{ number }}-${{ (action == 'synchronize' || action == 'reopened') && 'mark'
  || (action == 'labeled' && label.name != 'mutate') && github.run_id || 'mutate' }}
```

- `mutate` runs share a group and cancel each other: a newer ready or `mutate` label replaces an older run.
- `mark` runs share their own group and cancel each other, so an older push's edit can't land after a newer one's.
- A run for any other label gets a group of its own (its run id), so `auto-merged` or `hold` cancels nothing. So
  does `mutate` added to a draft, which mutates nothing and mustn't cancel a run that's still mutating.

### D3. A fresh run on purpose: the `mutate` label

Three ways were weighed:

- **Re-running the ready run.** A re-run reuses the original event: `github.sha` is the merge it checked out then. It
  mutates the head it measured before, not the current one, so it can't give a fresh report. It stays useful to retry
  a run that failed, and the docs say so.
- **`workflow_dispatch` with a pull request number.** It runs in the default branch's context. The mutate job would
  then run the pull request's code in a run whose caches (`setup-uv` saves its cache by default) are saved to
  `main`'s scope, where `main`'s own runs read them: pull request code could seed `main`'s cache. It would also need
  its own code to find the head, merge and base the event otherwise gives, and its own fork rule.
- **A label (chosen).** Adding `mutate` sends a `pull_request` `labeled` event whose payload is the pull request as it
  is now: `github.sha` is the current merge, and the base is the current base. Every job runs as on a ready event,
  with the same permissions, the same cache scope and the same fork rule. A person adds it in GitHub's UI; the
  coordinator or a worker with `gh pr edit <n> -R troupe-run/<repo> --add-label mutate`, which the guard allows.

The label is declared in `tofu/labels/workflow.json`, so every managed repository has it, like `hold` and
`auto-merged` (spec: labels). A repository added to the list later already has it. The plan creates it in each.

The `unlabel` job takes the label off as the run starts, alongside the mutation, so adding it again asks again: pull requests write, no checkout,
`gh api -X DELETE repos/<repo>/issues/<n>/labels/mutate`, where a 404 (already gone) is fine. It runs on a draft too,
so a label added to a draft doesn't linger and fire nothing later. On a fork's pull request the token can't write, so
it's skipped there, as `comment` is.

### D4. The head the report measured

The mutate job checks out `github.sha`, the merge of the pull request's head with its base. The head it measured is
that merge's second parent: `git rev-parse "$MERGE^2"`. That's taken from what was checked out, not the event's
`head.sha`, so it can't disagree with what was mutated. `mutation_pr.py run` takes it as `--pr-head` and writes it to
the report as `head`, which bumps the report to version 2 (the comment job reads only the report its own run wrote,
from the same delivered script, so there's no version 1 to read). `load_pr_report` refuses a `head` that isn't 40
lowercase hexadecimal characters, so nothing from the run of the pull request's code reaches the comment as Markdown.

The comment gets a second hidden line, `<!-- mutation-pr-head: <40 hex> -->`, after the marker (which stays first, so
an existing comment is still found), and a visible line: "Measured at `abc1234`, the pull request's head this run
mutated." The summary is the same text.

### D5. The notice, and the `mark` command

The notice sits right after the heading, between `<!-- mutation-pr-stale -->` and `<!-- /mutation-pr-stale -->`:

> **Not current.** This report measured `abc1234`; the pull request's head is now `def5678`. Later pushes weren't
> mutated. To mutate the current head, add the `mutate` label.

`mutation_pr.py mark BODY --current SHA` reads an existing comment's body, takes out any notice, and adds one when
the measured head (from the hidden line) isn't `SHA`. It's a pure function of the body and the head, so it's
idempotent: the same push marked twice gives the same body, and a head forced back to the measured one loses the
notice. A comment written before this change has no head line: the notice then says the report doesn't name the head
it measured and pushes since it was written weren't mutated. A head line that's there but malformed is an error
naming it, not a comment without one.

`comment REPORT --current SHA` renders the report and applies the same notice, so the comment job writes a report
already marked when the pull request moved on during the run.

The `mark` job: if the pull request is from this repository, find the comment as `comment` does (author and marker).
If there's none, write the summary ("this push wasn't mutated; the report runs once, when the pull request is marked
ready, or when the `mutate` label is added") and stop. Otherwise check out the base commit only, read the current
head from the API (`gh api repos/<repo>/pulls/<n> --jq .head.sha`, not the event's, which may be older by the time
the job runs), run `mark`, and edit the comment only if the body changed. Its summary says the push wasn't mutated and
names the head the report measured. It mutates nothing, runs no tests and holds no secret.

### D6. A push while the comment is written

The comment job reads the current head from the API, renders with `--current`, and writes. A push between that read
and the write would be missed, and a `mark` run that started before the comment existed found nothing to mark. So
after writing, the comment job reads the head again; if it changed, it renders again and edits. Any push before the
write is then seen by the second read, and any push after it by its own `mark` run, which finds the comment.

The other way round, a `mark` run that read the old report could write it back, marked, over the new one the comment
job wrote meanwhile (the two jobs are in different groups, so they can run at once; found in review). So `mark` reads
the comment again just before its write, and writes only if it's still the body it marked; if it changed, it marks
the new body, up to three times, then fails naming why. What's left is the moment between that read and the write,
with no script run in between. A shared job-level group wouldn't do: a newer pending job cancels an older pending one,
so a `mark` could cancel a waiting `comment`.

## Risks / Trade-offs

- **A label is one more thing in five repositories' label sets.** It's declared once, with the other workflow labels,
  and changes by pull request like them.
- **A stale report stays on the pull request.** That's the decision: it says it's not current and how to refresh it,
  and nothing reads it as a gate.
- **Two API reads per push in every guard target, listed or not.** `mark` finds no comment in an unlisted repository
  and stops; it's seconds, against 30–46 minutes of mutation per push before.
- **A run cancelled by a newer `mutate` label leaves the older comment.** It's then marked by the next push, and the
  newer run writes over it when it finishes.

## Migration Plan

The change reaches troupe through the guard delivery (troupe is the only listed repository; website and
claude-plugins receive neither file, and their copies don't change). The same plan creates `mutate` in troupe,
infrastructure, website, claude-plugins and .github. A pull request in troupe that already has a report keeps it: its
next push marks it with the "names no head" notice. Rollback is reverting this change and delivering again; the label
can stay unused.

## Open Questions

None. The trigger, the stale-report behaviour and the label were settled by the owner's decision and the binding
points of the task; D3 records why a label.
