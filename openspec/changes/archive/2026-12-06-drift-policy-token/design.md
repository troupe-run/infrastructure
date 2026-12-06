# Design

## Context

The drift job (`tofu.yml`'s `oob`) mints one installation token of the infrastructure App with read permissions only
(run-oob-check-daily design D2) and passes it to `scripts/oob.py --ci` as `GH_TOKEN`. Every read goes through
`oob.gh`, which runs `gh` with the process's environment. `plan-pr-members` added the `actions policies` check, which
lists `repos/troupe-run/infrastructure/actions/policies?has_parents=true` and reads each policy by its link. Its
design D6 left open whether `administration: read` could do that. Run 47626789260 answered: 403 (see proposal.md -
Why). The App itself already holds Administration write on infrastructure, since the apply manages its settings.

## Goals / Non-Goals

**Goals:**
- The policy reads in CI get a token that can do them; nothing else in the job does.
- What could write is held to reads by tests, at both the workflow's level and `oob.py`'s.
- A hand run keeps working with the owner's `gh` login and no new setup.

**Non-Goals:**
- Changing the App's permissions, or any other check's token.
- Checking the policy in hand runs only (option (b), not chosen).

## Decisions

### D1. A second token step, infrastructure only, `administration: write` only

After the read-only token, the job mints a second one with `actions/create-github-app-token` (same pinned version,
same `app-id` and key): `owner: troupe-run`, `repositories: infrastructure`, `permission-administration: write`, and
no other `permission-*` input. The action grants only the inputs listed (oob/README.md, "App tokens in workflows"), so
the token can't touch contents, issues or any other repository. Its output goes to the `oob.py` step as
`OOB_POLICIES_TOKEN`, beside `GH_TOKEN` (still the read-only token).

The action's post step revokes both tokens when the job ends, which is a call of the action's own and shortens how
long the write-capable token lives (an hour at most otherwise).

*Alternative:* one token with `administration: write` for the whole job. Simpler, but every check, and every
repository the job reads, would then hold a token that can change settings. Rejected by the owner's decision.

### D2. `oob.py` sends the policy reads, and only those, with the policy token

`run` takes a second fetch for the policy reads; `actions_policies` uses it and no other check does. `main` builds it
from `OOB_POLICIES_TOKEN`: `gh` gains an optional token, which it puts in the child process's environment as
`GH_TOKEN` for that one call, leaving `os.environ` untouched. Without the variable (a hand run), the policy reads use
the same `gh` as the rest, so the owner's login reads them, as today.

*Alternatives:*
- Run `oob.py` twice, once per token, with a check filter. The summary and exit code would then be split across two
  runs, and the filter is a new way to leave checks out, which the spec forbids for CI.
- Swap `GH_TOKEN` in `os.environ` around the policy check. Any read added later in the window would silently get the
  write-capable token.

### D3. A missing or empty policy token refuses, in CI before anything is read

- `OOB_POLICIES_TOKEN` set but empty (or only whitespace) is malformed input: `main` exits 2 naming the variable, in
  any mode. An empty token would otherwise fall through to the read-only one and fail later as a 403 that names the
  wrong cause.
- `--ci` without it exits 2 naming the variable, before any read. CI always sets it (D1), so its absence means the
  workflow lost the step, and the run should say so rather than fall back.
- A hand run without it is the normal case and reads with the owner's login.

### D4. Tests that hold the job to reads

Workflow level (`test_oob_job.py`):
- the job mints exactly two App tokens: the read-only one (unchanged checks), and the policy token with
  `repositories: infrastructure` and exactly `permission-administration: write`;
- the policy token's output is referenced once, as `OOB_POLICIES_TOKEN` in the `oob.py` step's env, and nowhere else
  in the workflow; `GH_TOKEN` there is still the read-only token;
- every step either `uses:` one of the actions the job needs (checkout, setup-uv, create-github-app-token) or runs only
  the commit-to-check `echo` or `scripts/oob.py --ci`, so no other step can call GitHub with either token.
Each rule has a mutation in the existing "each way the job can go wrong is named" table.

Script level (`test_oob_actions_policies.py`): with a recording fake for each fetch, the policy fetch receives only
the list read and each policy's read, and the main fetch receives neither; `test_each_policy_read_is_a_read` already
holds those arguments to GETs. `main` tests cover D3 (missing in CI, empty, set in a hand run) and that the token
reaches `gh`'s environment for the policy reads only.

### D5. The 403 message names the token

The unreadable message still names Administration write, and now says CI reads the policies with
`OOB_POLICIES_TOKEN`, so a future 403 points at that token rather than the open question in D6, which this change
closes.

## Risks / Trade-offs

- [A token that can change infrastructure's settings exists for the job's few minutes] → it's minted only in the
  `plan-main` environment, which only `main` can use; the job runs `main`'s code; it reaches one step; tests hold
  `oob.py` to GET for it; the action revokes it at the end.
- [Administration write may still not be enough for the repository-level read] → GitHub's docs list it, but only a
  run on `main` proves it (oob/README.md, "App tokens in workflows"). If the first drift run after the merge still
  gets a 403, the job fails naming the check, and option (b) goes back to the owner.

## Migration Plan

1. Merge. Nothing is applied: no OpenTofu file changes.
2. The next drift run on `main` (after CI passes on the merge, or the daily run) shows `actions policies` among the
   checks that ran. The after-merge step in tasks.md checks it.

Rollback: revert the commit. The drift job then fails on the policy check as it does today.
