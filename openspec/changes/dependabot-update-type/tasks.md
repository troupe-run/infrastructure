# Tasks

## 1. Fixtures

- [ ] 1.1 Add `scripts/tests/fixtures/auto_merge/troupe-619.json` and `website-185.json`, recorded on 2026-12-03 with
  `uv run scripts/auto_merge.py judge <repo> <n> --every --tape <file>` and trimmed as provenance.json describes, and
  their provenance entries. Verify a test loads each and judges it, failing today on "no update-type" for both
  conditions.

## 2. The rule

- [ ] 2.1 Read a missing `update-type` as None, and keep a present unreadable one an error (design D1). Verify with
  tests on troupe#619's and website#185's real commit messages, and the existing `security` case still unreadable.
- [ ] 2.2 Read `[build-system] requires` as a dependency list, and return the specifier moves from `versions_only`
  (design D4). Verify troupe#619's fifteen manifests pass the manifest check, and a changed `build-backend` doesn't.
- [ ] 2.3 Count a specifier move by its bounds paired by operator (design D2), raising with a reason. Verify with
  example tests (#619's range is patch, `<2` to `<3` is major, differing operators and `||` unreadable) and a property
  test that it agrees with `dependabot_issues.range_kind` wherever it returns a kind.
- [ ] 2.4 With no update type, take the largest of the lockfile move and the specifier moves, and require
  Dependabot's version to agree (design D2, D3). Verify troupe#619 and website#185 qualify; a disagreeing version
  (3.59.0 against the lockfile's 3.60.0), a widened major range, and no move at all are refused, each naming why.
- [ ] 2.5 `uv run scripts/check.py` passes.
