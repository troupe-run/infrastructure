# Design

## Context

See proposal.md, "Why". Four workflows here trigger on `pull_request_target`:

- `dependabot-dispatch.yml` (delivered to troupe, website and claude-plugins) on `[labeled, unlabeled]`, for its
  auto-merge job's `hold` path. Its two jobs take the dispatch App's key from the main-only `dependabot-dispatch`
  environment.
- `auto-merge.yml` (infrastructure only) on `[labeled, unlabeled]`, for the same `hold` path. Its job takes the merge
  App's key from the main-only `auto-merge` environment.
- `tofu-pr-plan.yml` (infrastructure only), which needs the event: it routes a pull request to a plan from main's
  code. The "pull request plan" policy (`oob/actions-policies.json`, spec: ci-apply) allows it there.
- `tofu.yml` names the event only in a comment.

What GitHub's default does, as observed (the docs give no date and no actor detail): in a public repository with no
Actions event policy, every `pull_request_target` run fails at startup with no jobs, whatever its `if:`s would
decide. From 2026-12-03 that has been troupe's, website's and claude-plugins's state. In infrastructure, once the one
policy existed (2026-12-06T09:55Z), `auto-merge.yml`'s and `dependabot-dispatch.yml`'s runs on the event started
again (success or skipped), though the policy names neither. So a policy lifts the default for the whole repository.
That behaviour is GitHub's to change, and nothing here should rest on it.

A `workflow_run` workflow runs main's copy of its file, with main's ref, so a main-only environment admits it. That
is how the dispatcher's other paths already reach the key.

## Goals / Non-Goals

**Goals:**

- A `hold` label change in any of the four repositories starts the evaluator, with no Actions policy in any of
  them.
- No delivered workflow triggers on an event GitHub can block by repository policy, and a check catches a new one.
- Keyed jobs keep running only from main's copy of their file.

**Non-Goals:**

- Changing `tofu-pr-plan.yml` or its policy. It needs `pull_request_target`, and its policy is declared and checked.
- Making the dispatcher Dependabot-only. Its auto-merge path serves every pull request (#611's alternative isn't
  needed once no run fails at startup).

## Decisions

### D1. A `pull_request` relay whose conclusion is the signal

`hold-label.yml`, named "hold label":

```yaml
on:
  pull_request:
    types: [labeled, unlabeled]
permissions: {}
jobs:
  hold:
    if: github.event.label.name == 'hold'
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - run: "true"
```

It reads nothing and passes nothing on. Its run concludes `success` for a `hold` change and `skipped` for any other
label. That conclusion is all a `workflow_run` listener reads. A `pull_request` run gets no secrets and only a
read-only token, from a fork or not, so the relay needs no environment and can reach no key. A pull request may
change its own copy of `hold-label.yml` (a `pull_request` run uses the merge commit's file). The most that can do is
make a run succeed, which starts one evaluation that judges every open pull request from main's code and reads
nothing from the event (spec: auto-merge, "The evaluator never runs a pull request's code"). A pull request can
already do the same by naming a workflow "CI".

A fork's pull request can start the relay, and the listeners hold a main-only environment's key, so the listeners
trust nothing the run carries. They read only fields GitHub sets on the completed run (`event_name`, and the run's
`path`, `conclusion` and `event`), take no pull request number, label, artifact or head ref from it, and run no code
but main's: the dispatcher checks out nothing, and auto-merge checks out `main` without credentials. auto-merge then
re-reads every open pull request's labels from the API itself. `scripts/tests/test_hold_label_workflow.py` pins this
for both listeners (the owner's rule: an external pull request never leaks a credential).

The `hold` decision stays in the relay's `if:`, so an `auto-merged` or `dependencies` label takes no runner. Only a
`hold` change takes one, for a few seconds.

*Alternatives:* an Actions policy in each target (option B) or one at the org (option C). The owner chose this
(2026-12-23). Passing the label through an artifact or the run's title was rejected: the conclusion carries the one
bit needed, and the listener reads nothing a pull request wrote.

### D2. The listeners reuse the verdict condition

dependabot-dispatch.yml and auto-merge.yml add "hold label" to `workflow_run.workflows` and drop
`pull_request_target`, along with the label clause of each job's `if:` (`IS_HOLD`). The relay's run has event
`pull_request`, so `CAN_CHANGE_A_VERDICT` in `scripts/tests/automation_events.py` already decides correctly:
`success` starts the evaluator, and `skipped` and `cancelled` don't. A relay `failure`, which `true` can't produce,
would start one harmless evaluation. One condition then covers every event the listeners get, and a test pins it to
the relay's real run events.

### D3. Where the decision is made

The spec's "The choice SHALL be made from the event, before a job starts" holds twice over. The relay's `if:` reads
the label event, and the listener's `if:` reads the relay's completed run. Neither starts a job for another label.

### D4. The class check

A new test reads every `.github/workflows/*.yml` and collects those whose `on:` names `pull_request_target`. Each
must be allowed by a policy in `oob/actions-policies.json`: an `active` policy with a `restrict_action_events` rule
whose `allowed_events` includes `pull_request_target`, and a `workflow_path.include` naming the file. A file in
`guard_files` or `mutation_report_files` fails whatever the policies say, because its targets hold none. The message
names the file and the fix (use `pull_request` with a `workflow_run` listener, or declare a policy). Today only
`tofu-pr-plan.yml` passes, and the test asserts that too, so the check can't pass vacuously.

### D5. Proven on a throwaway repository first

Before the workflows change, `troupe-run/infra-probe-hold-label` (public, no policy) shows:

1. A `pull_request_target` label run fails at startup there: the control, so the probe repository behaves like the
   targets.
2. A `hold` label on a same-repository pull request starts the relay, which succeeds, and its completion starts a
   `workflow_run` listener on main that reaches a main-only environment. Another label's run is skipped, and the
   listener's job is skipped for it.
3. A pull request whose branch predates the relay file still relays, since a `pull_request` run uses the merge
   commit's file.

The relay's completed runs, as the API returns them, become fixtures in `scripts/tests/fixtures/automation-events/`
(the fixtures there are real events). The probe repository is deleted afterwards.

## Risks / Trade-offs

- **Two runs where there was one.** A `hold` change now takes the relay's run and the listener's, and every other
  label change creates two skipped runs (plus rerun-capacity's skipped run for each completion, as for every
  workflow). Skipped runs take no runner, and `hold` changes are rare: none in the 12 days #590 measured.
- **A conflicted pull request doesn't relay.** GitHub starts no `pull_request` run while a pull request has a merge
  conflict. Such a pull request can't be queued (spec: auto-merge, "GitHub reports no merge conflict"), and a
  queued one that becomes conflicted is dropped by the queue, so the evaluator has nothing to take out. The next
  evaluation judges it as usual.
- **A fork's first-time contributor.** Their relay run waits for approval, as their CI does. A `hold` change on such a
  pull request reaches the evaluator once the runs are approved, or else at the next event or the backstop.
- **The 15-minute backstop** still catches anything a relay misses, best-effort as now.

## Migration Plan

1. The pull request changes infrastructure's `hold-label.yml`, `auto-merge.yml` and `dependabot-dispatch.yml`. On
   merge, infrastructure's own label path moves to the relay at once (main's copies run).
2. The owner approves the apply's plan. It delivers `hold-label.yml`, the changed `dependabot-dispatch.yml` and the
   regenerated `.github/guard-delivery.json` and `.github/dependabot.yml` (which leaves delivered workflows out of
   Dependabot's Actions updates) to each of **troupe, website and claude-plugins**: four files per target. Until then the targets fail at startup as they do today, so the delivery's timing risks nothing.
3. After the delivery, a `hold` label is added to and removed from a pull request in a target, and the resulting
   relay, dispatcher and auto-merge runs are recorded on #595. A day's runs are then checked for `startup_failure`.

Rollback: revert the commit. The next delivery puts back the old dispatcher and deletes `hold-label.yml` from the
targets, which brings back today's startup failures and nothing worse.
