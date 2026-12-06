# Tasks

## 1. oob.py sends the policy reads with their own token

- [ ] 1.1 `gh` takes an optional token, put in the child's environment as `GH_TOKEN` for that call only; `run` takes a
  policy fetch that only `actions_policies` uses (design D2). Verify with tests: the policy fetch gets only the list
  and per-policy reads, the main fetch neither, and `os.environ` is unchanged after a call with a token.
- [ ] 1.2 `main` reads `OOB_POLICIES_TOKEN`: empty refuses in any mode, missing refuses with `--ci`, both exit 2
  before any read, naming the variable; set, it goes only to the policy reads (design D3). Verify with `main` tests
  for each case.
- [ ] 1.3 The unreadable message and the docstrings name the policy token instead of the open question (design D5).
  Verify with the existing refused-read tests, updated to look for the variable's name.

## 2. The drift job mints the policy token

- [ ] 2.1 Add the second `create-github-app-token` step (infrastructure, `permission-administration: write` only) and
  pass its output to the `oob.py` step as `OOB_POLICIES_TOKEN` (design D1). Verify with `test_oob_job.py`.
- [ ] 2.2 Extend `test_oob_job.py` with design D4's workflow rules, each with a mutation that names it. Verify the new
  mutations fail against a copy of the job without the rule, and the whole file passes.

## 3. Docs

- [ ] 3.1 `README.md` and `oob/README.md` say the drift job's two tokens, what each reads, and why the policy token can
  write. Verify by reading them against design D1-D3, and `uv run scripts/check.py` passes.
- [ ] 3.2 `openspec validate drift-policy-token --strict` passes.

## Workflow follow-up

- Archive the change on the branch once the review is clean.
- After the merge, the first drift run on `main` lists `actions policies` among the checks that ran (its summary), or,
  if it still gets a 403, the result goes to the owner with option (b) (design, Migration Plan).
- After the merge, comment on #509 with the PR and the archived change, and check its card says Done.
