## RENAMED Requirements

- FROM: `### Requirement: troupe has release-please's labels`
- TO: `### Requirement: Each repository that releases has release-please's labels`

## MODIFIED Requirements

### Requirement: Each repository that releases has release-please's labels
The label sets of troupe and claude-plugins, the repositories that release with release-please, SHALL include
`autorelease: pending` and `autorelease: tagged`, declared once in their own set with a colour and a description,
because release-please finds its release pull request by these labels and a label it made by itself would be removed
by the next apply. No other repository SHALL get them until it releases.

#### Scenario: The labels are created on troupe
- **WHEN** a plan runs after the release labels are declared
- **THEN** it shows `autorelease: pending` and `autorelease: tagged` being created on troupe-run/troupe with the
  declared colour and description, and no other label on any repository changing

#### Scenario: The labels are created on claude-plugins
- **WHEN** a plan runs after claude-plugins' label set gains the release set
- **THEN** it shows `autorelease: pending` and `autorelease: tagged` being created on troupe-run/claude-plugins with
  the same colour and description as on troupe, and no other label changing

#### Scenario: A release label edited by hand
- **WHEN** someone changes the colour or description of `autorelease: pending` on troupe or claude-plugins on GitHub
- **THEN** the next plan shows it changing back, and the label stays on every pull request that carries it

#### Scenario: Another repository
- **WHEN** a plan runs for infrastructure, `.github` or website
- **THEN** it shows no `autorelease:` label on them
