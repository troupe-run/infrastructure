# dependabot-issues fixtures

Payloads read from the real API on 2026-10-27 (dependabot-issues, task 3.1), for
`scripts/tests/test_dependabot_issues.py`. Each is trimmed only to the fields `scripts/dependabot_issues.py`
reads. Tests that need another value (a closed state, a missing closing line, another author) change that one
field of these files, so every shape is GitHub's own.

Pull requests, each read with
`gh api repos/troupe-run/<repo>/pulls/<n> --jq '{number,title,state,user:{login:.user.login,type:.user.type},head:{ref:.head.ref},body,merged_at,closed_at,updated_at,html_url}'`:

| File | What it shows |
|---|---|
| `pull-website-44.json` | a patch update (zod 4.6.5 → 4.6.7), one of #172's test cases |
| `pull-website-55.json` | a major update (typescript 6.0.3 → 7.0.2) |
| `pull-website-58.json` | a scoped name (`@axe-core/playwright`), whose branch has a `/` inside the dependency |
| `pull-website-54.json` | a title from before the config, starting `build(deps):` |
| `pull-troupe-175.json` | `Update … requirement from <range> to <range>`: a requirement update, whose versions are ranges |
| `pull-troupe-181.json` | the same, read on 2026-10-29 (guard-requirement-range): bounds reordered between the ranges |
| `pull-infrastructure-184.json` | a `github-actions` update |
| `pull-troupe-174.json` | a runtime dependency of shipped packages (eventsourcing 9.5.5 → 9.5.6), read on 2026-10-31 (security-updates-release, task 3.2): merged, so tests reopen it and drop its `Closes` line |
| `pull-website-168.json` | read on 2026-12-04 (dependabot-relink, task 1.1): a pull request Dependabot reused in place for a newer update (Starlight 0.43.1 → 0.43.2, branch still `…/starlight-0.43.1`) after website#190 completed its issue #172; no `Closes` line |

Others:

| File | Read with |
|---|---|
| `issue-website-21.json` | `gh api repos/troupe-run/website/issues/21 --jq '{number,title,state,state_reason,user:{login:.user.login,type:.user.type},body,labels:[.labels[].name],milestone:(.milestone\|if . then {number,title} else null end),closed_at,html_url}'`: an issue a bot opened, whose shape the App's issues share; tests change its author, labels and body |
| `issue-website-172.json` | the same command for website#172, on 2026-12-04 (dependabot-relink, task 1.1): an issue the App opened for #168, closed as completed by website#190, titled for 0.42.11 → 0.43.1, with a marker that names no versions |
| `alerts-website.json` | `gh api 'repos/troupe-run/website/dependabot/alerts?per_page=100' --paginate --jq '[.[]\|{number,state,dependency:{package:{ecosystem:.dependency.package.ecosystem,name:.dependency.package.name},manifest_path:.dependency.manifest_path},security_vulnerability:{first_patched_version:.security_vulnerability.first_patched_version}}]'`, on 2026-10-30 (needed-for-milestones, task 1.3): every alert, open and fixed, so a test reads the open ones as the run's `state=open` does; zod, fast-uri and postcss-selector-parser are open, undici is fixed |
| `milestones-website.json` | `gh api 'repos/troupe-run/website/milestones?state=open&per_page=100' --jq '[.[]\|{number,title,state}]'`: numbers that don't follow the version |
