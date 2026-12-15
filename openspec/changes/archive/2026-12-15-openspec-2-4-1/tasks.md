# Tasks

## 1. Move the pin and re-capture the fixtures

- [x] 1.1 In `.github/workflows/guard.yml`, set `OPENSPEC_VERSION: 2.4.1`. Verify `git diff` shows that one line
  changed in the file.
- [x] 1.2 Re-capture `scripts/tests/fixtures/openspec-strict/{pass,fail}` with 2.4.1 (design D3): in a scratch copy of
  each fixture's `openspec/` tree run `npx --yes @fission-ai/openspec@2.4.1 validate --all --strict --json
  --no-interactive` with `OPENSPEC_TELEMETRY=0`, replace the root path with `/probe/<name>`, and write `report.json`,
  `status` and `stderr`. Verify the diff against the 2.0.0 capture is only `durationMs`. Move
  `test_guard_openspec.py`'s docstring, `version=` values, the stub's `--version` output and expected messages from
  2.0.0 to 2.4.1, and run `uv run pytest scripts/tests/test_guard_openspec.py` until it passes.

## 2. Regenerate this repository's OpenSpec files

- [x] 2.1 With 2.4.1, run `openspec update --dry-run --json` and keep its list. Verify it lists no locally edited file
  to keep. Then run `openspec update` and `openspec init --scope project --tools claude` (design D4). Verify
  `git status --short` shows exactly the six `.agents/skills/openspec-*/SKILL.md` changed, `.agents/skills/openspec/`
  and the `.claude/skills/openspec` link added, and `skillsScope: project` as the only change to
  `openspec/config.yaml`; and that `update --dry-run --json` then reports `"asks": false` and no change.

## 3. The weekly check

- [x] 3.1 Write `scripts/tests/test_openspec_pin.py` first, from the spec's scenarios: the pin read (plain, quoted,
  commented; missing, twice, a range, a tag, a pre-release refused naming `guard.yml` and the value); npm's answer
  (current, newer, older, `2.10.0` against `2.9.0`; a failed request, bad JSON, the wrong name and a non-exact version
  refused naming the registry); the issue kept (opened when behind and none open, body replaced when either version
  differs, left alone when it matches, closed with a comment when caught up, nothing when current and none open); a
  failure touching no issue; and run outside GitHub Actions printing what it would do and touching nothing. Use an
  injected `gh` and registry fetch, with a fixture of the registry's real answer saved from
  `https://registry.npmjs.org/@fission-ai%2Fopenspec/latest`. Verify the tests fail before the script exists.
- [x] 3.2 Write `scripts/openspec_pin.py` (standard library only; design D1, D5): read the pin, fetch `latest`, find
  the open issue through the REST issues list by title and the `dependencies` label, open, edit or close it, and write
  `issue-url=<url>` to `--github-output` when it opened one. Exit 0 when it read both versions, whether or not the pin
  is behind; 2, with the reason, when it couldn't read something. Verify 3.1's tests pass, and run it locally to see it
  print what it would do against the real registry and issues.
- [x] 3.3 Write `.github/workflows/openspec-pin.yml`: Mondays and `workflow_dispatch` only; a `check` job with
  `contents: read`, `issues: write` and `GH_TOKEN: ${{ github.token }}`; a `board` job in the `board` environment with
  `permissions: {}`, run only when `check` hands over an issue URL, that checks the URL is an issue in
  troupe-run/infrastructure before `gh project item-add 1 --owner troupe-run`, as in `dependency-report.yml`. Pin
  actions by full SHA as the other workflows do. Add `scripts/tests/test_openspec_pin_workflow.py` holding those
  properties, on the pattern of `test_dependency_report_workflow.py`, and verify it passes.
- [x] 3.4 Put the procedure in the issue's body (design D12): work out each repository's `openspec update` diff at
  `latest` first, then validate, then move the pin and regenerate here, then a small pull request in each repository
  for anything outside the delivered files. Add a test that the body says these in that order, and verify the tests
  pass.

## 4. Deliver the skills, and check the links

- [x] 4.1 Write the `skill-links` tests first in `scripts/tests/test_guard_skill_links.py` (design D9, D10), on git
  repositories built in a temporary directory: every skill with its link passes; a missing link, a regular file holding
  the path, and a link to another skill each fail naming the skill and what was found, with the fix; a missing link for
  a pending name passes and says it's pending, and a wrong one for it still fails; a repository with no
  `.agents/skills/` passes; and `guard.py ci` reports the rule on a push. Verify they fail before the rule exists.
- [x] 4.2 Add `skill-links` to `scripts/guard.py`: read `.agents/skills/<name>/SKILL.md` and `.claude/skills/<name>`
  from the head commit's tree (mode and blob), with `SKILL_LINKS_PENDING = frozenset({"openspec"})`, and run it from
  `run_ci_entry`, after `capability-label`, with its notes printed as `openspec-strict`'s are. Verify 4.1's tests pass,
  and that the rule passes on this repository's head and on troupe's, website's and claude-plugins' `main`.
- [x] 4.3 Add the rule to the rules table in `docs/development-workflow.md`, with its fix. Verify the docs tests pass.
- [x] 4.4 In `tofu/guard_delivery.tf`, add the eleven files under `.agents/skills/` to `guard_files` (design D7, D8),
  with a comment naming the spec and design. Set this repository's `.agents/skills/.openspec-target` to
  `claude own-files` if it isn't. Verify the delivery tests (`test_delivery_targets.py`, `test_guard_delivery.py`) pass,
  that each target's list names the eleven files, and that no `.claude/skills/` path or `openspec/config.yaml` is
  delivered.
- [x] 4.5 Add `.agents/skills/` and `.claude/skills/` to `DEPENDS_ON` in `scripts/guard_tests_needed.py`, so a
  change to a delivered skill or a link runs the guard's tests on every OS. Verify `test_needs_guard_tests.py` passes.
- [x] 4.6 Import, in `tofu/imports.tf`, the seven OpenSpec files troupe, website and claude-plugins already hold (the
  six `openspec-*` skills and `.openspec-target`), since `overwrite_on_create = false` fails a create over them; the
  router's four new files are created (review of 36197c28). Verify `test_delivery_targets.py` fails when one is left
  out and passes as written. The plan's half is in the follow-up below.

## 5. Docs

- [x] 5.1 In "Moving the OpenSpec version", say that a newer release opens "OpenSpec pin
  is behind" on the board each week until the pin moves, and that the move still follows this procedure. Add the new
  workflow and script to the README's file table. Verify with `git grep -n "OpenSpec pin is behind"` and lines within
  120 columns.
- [x] 5.2 Write the procedure into "Moving the OpenSpec version" (design D12): the skills are delivered from here; work
  out each repository's `openspec update` and `init --scope project` diff at the new version in a scratch copy first;
  validate; move the pin and regenerate here; a small pull request in each repository for anything outside the
  delivered files. Name `skill-links` and the pending router link. Verify lines within 120 columns.
- [x] 5.3 Move "Moving the OpenSpec version", "The guard check's Node version" and "The guard's Python version" to
  `docs/tool-versions.md`, leaving a one-line pointer under each heading, since 5.2 took `docs/development-workflow.md`
  past its size ceiling (coordinator, 2026-12-15, on the owner's direction of 2026-12-13 to split rather than raise).
  Point every link at the new page, and lower the ceiling to the file's new size rounded up to the next KiB, as #553
  did. Verify with the size gate and `git grep -n moving-the-openspec-version`.
- [x] 5.4 Put the `skill-links` requirement in the `guard-delivery` delta rather than `development-workflow`, whose
  main spec the archive's sync took past its size ceiling. Verify the size gate passes after the archive.

## 6. Verify and commit

- [x] 6.1 Run `npx --yes @fission-ai/openspec@2.4.1 validate --all --strict` here and verify it passes, the active
  change included.
- [x] 6.2 Run ruff, ruff format and mypy over the new and changed Python, and fix every finding.
- [x] 6.3 With the slot, run `uv run scripts/check.py` and verify it passes. Commit, signed off with `git commit -s`.

## Workflow follow-up

- File, on the board as Todo and blocked by #577, one issue each in troupe, website and claude-plugins: add the
  `.claude/skills/openspec` link and `skillsScope: project` in `openspec/config.yaml` (design D10). File one here,
  blocked by those three, to empty `SKILL_LINKS_PENDING` and check for `skillsScope: project` (design D10).
- Open a follow-up issue on the board to add `openspec-pin.yml` to `scripts/watched-schedules.json` after its first
  scheduled run (design D6).
- Open a draft pull request that says `Closes #577`, records each governed repository's 2.4.1 validation result (with
  the commit validated) and the `openspec update` diff report, and names exactly which delivered files change in
  troupe, website and claude-plugins.
- Done: the docstring issues troupe#809 and claude-plugins#12 (owner's choice, 2026-12-15).
- Act on Claude's review; archive on the branch and run the full check again before the plan reaches the owner.
- Once the pull request is ready and its plan is posted, check that it shows exactly 21 imports and 12 creates under
  `.agents/skills/` and nothing destroyed or replaced, and cite it in the pull request before ready-to-queue (task
  4.6; it stands in for a probe repository, coordinator, 2026-12-15).
- Before asking for the delivery plan's approval, run 2.4.1's `openspec validate --all --strict` over each governed
  repository's `main` again, and name the result in the pull request.
- After the merge and the apply, check that the delivered `guard.yml` in troupe, website and claude-plugins pins 2.4.1,
  that their `.agents/skills/` match this repository's, that their `guard` check passes with the router's link pending,
  that `openspec-pin.yml`'s first run (by hand) succeeds and opens no issue, and that #577 is closed and its card says
  Done.
