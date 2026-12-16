# dependabot-dispatch fixtures

`runs.json` holds four of troupe's runs, read from the real API on 2026-12-03 (dependabot-rebase-closes, task 1.1)
with `gh api repos/troupe-run/troupe/actions/runs/<id> --jq '{id,name,path,event,head_branch,created_at}'`. Each run's `conclusion` was
added on 2026-12-16 from the same API (quiet-automation), since the auto-merge job's condition reads it. The
`workflow_run` event carries the same run object, so `scripts/tests/test_dependabot_dispatch_workflow.py` evaluates
the dispatcher's job conditions against these fields.

| Run | What it shows |
|---|---|
| 47064980200 | a "Dependabot Updates" run started by `@dependabot rebase` on troupe #574: its `name` is the update's title, not the workflow's name, and its `path` is `dynamic/dependabot/dependabot-updates` |
| 47065166704 | CI on the same pull request after the rebase |
| 47065166840 | `guard` on it |
| 47065166676 | `claude review` on it |
