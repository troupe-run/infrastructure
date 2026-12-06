## RENAMED Requirements

- FROM: `### Requirement: Auto-merge is on in the three governed repositories`
- TO: `### Requirement: Auto-merge is on in the governed repositories`

## MODIFIED Requirements

### Requirement: The evaluator runs on events and on a backstop
The evaluator SHALL run when CI, `guard` or the review completes, or a pull request's labels change, in troupe,
infrastructure, website or claude-plugins, and every 15 minutes as a backstop. Each run SHALL judge every open pull
request in those four repositories.

#### Scenario: A conversation is resolved
- **WHEN** the last open conversation on a qualifying pull request is resolved, which starts no workflow
- **THEN** the next backstop run judges it and queues it

#### Scenario: CI completes in troupe
- **WHEN** CI completes on a troupe pull request
- **THEN** troupe's dispatcher starts the evaluator, which judges that pull request

#### Scenario: CI completes in claude-plugins
- **WHEN** CI completes on a claude-plugins pull request
- **THEN** claude-plugins's dispatcher starts the evaluator, which judges that pull request

### Requirement: Auto-merge is on in the governed repositories
OpenTofu SHALL set `AUTO_MERGE` to `on` in troupe, infrastructure and website, as the owner decided after the dry-run
week (#320, 2026-11-28), and in claude-plugins from its governance (#494). Changing any of them SHALL be a reviewed
change to the declaration and a plan the owner approves; setting one to `off` on GitHub stays the break-glass.

#### Scenario: The declared switches
- **WHEN** the declaration in `tofu/` is read
- **THEN** `AUTO_MERGE` is `on` in troupe, infrastructure, website and claude-plugins, and declared for no other
  repository

#### Scenario: A qualifying pull request after the apply
- **WHEN** a pull request in any of the four repositories qualifies
- **THEN** it is queued and labelled `auto-merged`, and gets no "would have queued" comment

## ADDED Requirements

### Requirement: claude-plugins protects what its plugins run and what its check trusts
In claude-plugins, auto-merge SHALL treat as protected, besides the defaults: `scripts/**`, the check and its tests;
`.claude-plugin/**`, the catalogue that says where each plugin is fetched from; and any plugin's hooks (`**/hooks/**`)
and MCP servers (`**/.mcp.json`), which run commands on every machine that enables the plugin. A skill's Markdown
SHALL NOT be protected by this (owner, 2026-12-06).

#### Scenario: A change to the catalogue
- **WHEN** a qualifying claude-plugins pull request changes `.claude-plugin/marketplace.json`
- **THEN** it isn't queued

#### Scenario: A plugin's hook
- **WHEN** a claude-plugins pull request adds `plugins/x/hooks/hooks.json`
- **THEN** it isn't queued

#### Scenario: A skill's text
- **WHEN** a claude-plugins pull request changes only a skill's `SKILL.md` and passes every other condition
- **THEN** auto-merge queues it
