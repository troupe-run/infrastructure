# OpenSpec pin fixtures

Payloads read from the real services on 2026-12-15 (openspec-2-4-1, task 3.1), for
`scripts/tests/test_openspec_pin.py`. A test that needs another value changes that one field of these files, so every
shape is the service's own.

| File | Read with |
|---|---|
| `registry-latest.json` | `curl -sS https://registry.npmjs.org/@fission-ai%2Fopenspec/latest`, whole |
| `issues.json` | `gh api 'repos/troupe-run/infrastructure/issues?state=all&labels=dependencies&per_page=100'`, pull request 570 and issue 571, then `gh api repos/troupe-run/infrastructure/issues/338` (opened by the workflow's token, so its `user.login` is `github-actions[bot]`). Each is trimmed to `number`, `title`, `state`, `html_url`, `user.login`, `labels[].name`, `pull_request.url` where there is one, and the first 200 characters of `body` |

`gh api --paginate --slurp` returns the pages as a list of lists; the tests wrap `issues.json` in one.
