## MODIFIED Requirements

### Requirement: The settings' sources plan only on the owner's route
A pull request SHALL plan only after the owner's approval when it changes a target's generated settings
(`tofu/claude-settings/`) or the plugin policy (`tofu/claude-plugins.json`), though they are data under `tofu/`: they
are delivered to other repositories and run there (spec: pr-plan-routes, member route). The plan's summary SHALL name each
such file.

#### Scenario: A member changes a target's generated settings
- **WHEN** a member's pull request changes only `tofu/claude-settings/troupe.json` and `tofu/dns.json`
- **THEN** its plan waits for the owner's approval, and the summary names `tofu/claude-settings/troupe.json` as the
  source of a delivered file

#### Scenario: A member changes the plugin policy
- **WHEN** a member's pull request changes `tofu/claude-plugins.json`
- **THEN** its plan waits for the owner's approval, and the summary names it

#### Scenario: Other data still takes the member route
- **WHEN** a member's pull request changes only `tofu/dns.json`
- **THEN** its plan is posted without the owner approving anything
