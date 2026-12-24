# infrastructure's protected scripts

Auto-merge ([pull-requests.md](pull-requests.md#auto-merge)) never queues a change to a protected path. In this
repository every file under `scripts/` is protected, and `auto-merge.toml`'s `[repositories.infrastructure]
unprotected` list lifts a few (owner, 2026-12-17, #587). A new file is protected until a pull request the owner merges
lists it there, with its row here. `unprotected` can't lift a default entry (the guard, the check) or a delivered file.

A file stays protected when any of these holds:

- **delivered**: `tofu/guard_delivery.tf` copies it into troupe, website and claude-plugins;
- **write token**: a workflow job runs it holding a write token or an App's key;
- **secrets**: it runs in a job with the OpenTofu secrets in its environment, or reads 1Password;
- **imported**: a protected script imports it, so its code runs as that script;
- **decides green**: it decides whether a required check passes or is skipped;
- **workflow security**: it enforces a security property of the workflows.

`scripts/tests/test_auto_merge_protected_scripts.py` holds this table to the code: each row's "Protected" must match
what auto-merge decides, every file in `scripts/` must have a row, and no unprotected file may be delivered, run by a
workflow or imported by a protected script.

| File | Protected | Reason |
|---|---|---|
| `auto_merge.py` | yes | write token: the merge App's key (contents, issues, pull requests, merge queue) |
| `auto_merge_actions.py` | yes | imported by `auto_merge.py`; write token |
| `auto_merge_config.py` | yes | imported by `auto_merge.py`: it reads `auto-merge.toml`, which decides what's protected |
| `auto_merge_dependabot.py` | yes | imported by `auto_merge.py`; write token |
| `auto_merge_flaky.py` | yes | imported by `auto_merge_requeue.py`; write token |
| `auto_merge_git.py` | yes | imported by `auto_merge.py`; write token |
| `auto_merge_github.py` | yes | imported by `auto_merge.py`; write token (it sends the App's writes) |
| `auto_merge_queue.py` | yes | imported by `auto_merge.py`; write token (it queues) |
| `auto_merge_requeue.py` | yes | imported by `auto_merge.py`; write token (it re-queues) |
| `auto_merge_runs.py` | yes | imported by `auto_merge.py`; write token |
| `board_options.py` | yes | write token: the board App (organization projects: write), `tofu.yml`; secrets; imported by `oob.py` |
| `check-paths.toml` | yes | decides green; a default entry |
| `check.py` | yes | decides green: what the required check runs; a default entry |
| `ci_paths.py` | yes | delivered |
| `claude_settings.py` | no | run by hand; no workflow, token or secret. What it writes, `tofu/claude-settings/`, stays protected by `tofu/**` |
| `commit_state.py` | yes | write token: commits the state to `main`; imported by `hook_modes.py` |
| `delivery_preview.py` | yes | decides green: the delivery-preview result a delivery needs |
| `dependabot_config.py` | no | run by hand; no workflow, token or secret. What it writes, `tofu/dependabot/`, stays protected by `tofu/**` |
| `dependabot_github.py` | yes | imported by `dependabot_issues.py`; write token |
| `dependabot_issues.py` | yes | write token: the Dependabot App (issues, pull requests: write) |
| `dependabot_tracking.py` | yes | imported by `dependabot_issues.py`; write token |
| `generated_files.py` | no | run by hand; no workflow, token or secret. What it writes, `.gitattributes`, stays protected by a default entry (`**/.gitattributes`, #603) |
| `guard.py` | yes | delivered; a default entry |
| `guard_claude.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_commits.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_facts.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_gh.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_gh_words.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_github.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_pr.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_push.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_pytest.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_range.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_shell.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `guard_tests_needed.py` | yes | decides green: whether `guard tests` runs; a default entry (`scripts/guard_*.py`) |
| `guard_wording.py` | yes | delivered; a default entry (`scripts/guard_*.py`) |
| `hook_modes.py` | yes | secrets (the plan job); write token (the apply job, contents: write) |
| `main_ci.py` | yes | secrets (the plan job) |
| `milestone_review.py` | yes | secrets and write token (the plan jobs, the infrastructure App) |
| `mutation.json` | yes | delivered |
| `mutation_children.py` | yes | delivered |
| `mutation_issues.py` | yes | write token: the test-quality App (issues: write), the mutation issue writer |
| `mutation_locator_check.py` | no | a developer's check of mutmut's diffs, run by hand; no workflow, token or secret; nothing imports it |
| `mutation_pr.py` | yes | delivered; write token (pull requests: write, its report comment) |
| `mutation_report.py` | yes | delivered |
| `mutation_run.py` | yes | delivered |
| `mutation_settings.py` | yes | delivered |
| `mutation_show.py` | yes | delivered |
| `mutation_state.py` | yes | delivered |
| `oob.py` | yes | secrets and write token (the infrastructure App, administration: write) |
| `openspec_pin.py` | yes | write token: `GITHUB_TOKEN` with issues: write |
| `plan_checks.py` | yes | secrets (the plan jobs) |
| `plan_comment.py` | yes | secrets and write token (it posts the plan) |
| `plan_needed.py` | yes | decides green; imported by `plan_route.py` |
| `plan_route.py` | yes | decides green: whether a pull request is planned, and whether its plan waits for the owner |
| `plan_secrets.py` | yes | secrets (the plan jobs) |
| `plan_target.py` | yes | secrets (the plan job); imported by `main_ci.py` |
| `python_pin.py` | yes | workflow security: every workflow `uv run` takes `--no-config`, so a pull request's checkout can't choose uv's settings |
| `quality_audit.py` | yes | delivered |
| `quality_gates.py` | yes | delivered; a default entry |
| `queue_passed.py` | yes | decides green: a push to `main` skips the checks the merge queue passed |
| `runner_capacity.py` | yes | delivered; write token (actions: write, it re-runs) |
| `runner_capacity_sweep.py` | yes | delivered; write token (actions: write, it re-runs after each judge and hourly) |
| `tofu.py` | yes | secrets: 1Password and the OpenTofu secrets |
| `tofu_text.py` | yes | imported by `check.py` and `delivery_preview.py` |
| `watch_schedules.py` | yes | write token: `GITHUB_TOKEN` with issues: write |
| `watched-schedules.json` | no | data that `watch_schedules.py` (protected) reads at run time: which workflows' schedules it watches and reports on. A change runs no code, and the owner accepted it unprotected (2026-12-17) |
| `tests/` | no | tests and their fixtures: CI runs them with contents: read and no secret |
