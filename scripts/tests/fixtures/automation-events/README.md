# automation-events fixtures

Real events from troupe-run's repositories, against which the tests evaluate the `if:`s of `rerun-capacity.yml`,
`auto-merge.yml` and `dependabot-dispatch.yml` (quiet-automation, task 1.2).

`runs.json` holds one completed run for each (workflow, event, conclusion) case those conditions tell apart, chosen
from #590's measured window (2026-12-04 to 12-15) and read again on 2026-12-16 with
`gh api repos/troupe-run/<repo>/actions/runs/<id> --jq '{id,name,path,event,conclusion,head_branch,created_at,actor:
.actor.login,triggering_actor: .triggering_actor.login}'`, with `repository` added. A `workflow_run` event carries
the same run object as `github.event.workflow_run`. It covers CI, `guard` and the review on a pull request, a push and
a merge group, each passing, failing, cancelled or skipped where that happened, plus two auto-merge runs replaced in
their queue (no jobs) and a dependabot-dispatch run that failed at startup. The two "hold label" runs, a `hold`
change's `success` and another label's `skipped`, are from the throwaway repository `troupe-run/infra-probe-hold-label`
on 2026-12-23, read the same way (hold-label-relay, task 1.2): the relay had run nowhere else yet.

`suites.json` holds completed check suites, the fields a `check_suite` event carries as `github.event.check_suite`,
read on 2026-12-24 with `gh api repos/troupe-run/<repo>/commits/<sha>/check-suites` (event-driven-backstops, task
1.2): DCO's `action_required` suite on the throwaway `troupe-run/infra-probe-check-suite`'s unsigned commit, which
started that repository's `check_suite` workflow (run 51577900935, which logged `slug=dco`), and DCO's and GitHub
Actions' suites on an infrastructure pull request's head. GitHub starts no workflow for a suite Actions made, so
that row only shows what the conditions skip if one ever did.

`labels.json` holds the label changes that reach the "hold label" workflow as `github.event.action` and
`github.event.label.name`. The `auto-merged` and `dependencies` rows are real issue events (`issue_event_id`, read
with `gh api repos/troupe-run/<repo>/issues/events`). The two `hold` rows are real too, from the same probe on
2026-12-23, since no pull request in troupe, infrastructure or website had ever had `hold` added or removed (issue
events read 2026-12-16).
