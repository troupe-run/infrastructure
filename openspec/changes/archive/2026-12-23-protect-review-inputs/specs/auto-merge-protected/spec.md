# Spec Delta

## ADDED Requirements

### Requirement: What steers Claude's review is protected
In every governed repository, a pull request SHALL NOT be queued when it changes a file that, once merged, changes
what Claude's review of later pull requests reads or how its session runs: any `.gitattributes`, at the root or
nested, and every path the review restores from the base branch before it starts, `CLAUDE.md` included (owner,
2026-12-23, #603).

#### Scenario: Marking a file generated
- **WHEN** a troupe pull request changes the root `.gitattributes`
- **THEN** it isn't queued

#### Scenario: A nested attributes file
- **WHEN** a website pull request adds `src/.gitattributes`
- **THEN** it isn't queued

#### Scenario: The review's instructions
- **WHEN** a pull request in any governed repository changes only `CLAUDE.md`
- **THEN** it isn't queued

#### Scenario: The review session's search and tools
- **WHEN** a pull request adds `.ripgreprc` or a root `.mcp.json`
- **THEN** it isn't queued

#### Scenario: A newly restored path
- **WHEN** the review workflow starts restoring a path from the base branch and `auto-merge.toml` doesn't protect it in
  every governed repository
- **THEN** infrastructure's check fails, naming the path
