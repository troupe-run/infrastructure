## MODIFIED Requirements

### Requirement: Agents' gh commands are allow-listed
In a Claude Code session, a `gh` command SHALL be allowed only if it is on the allow-list:
- a read;
- an everyday workflow write: pull requests, issues, comments, sub-issues, project items, running workflows;
- a write to a throwaway repository in `troupe-run`;
- a request for a built-in command's help.

Anything else SHALL be refused, including an unknown subcommand, an extension or an alias. The list SHALL be kept in
one place.

#### Scenario: A read
- **WHEN** an agent runs `gh run view`, `gh pr checks`, a `gh api` `GET`, or a GraphQL query with no mutation
- **THEN** the command is allowed

#### Scenario: A workflow write
- **WHEN** an agent runs `gh pr create`, `gh issue comment`, `gh pr ready`, or `gh project item-add`
- **THEN** the command is allowed

#### Scenario: An unknown subcommand
- **WHEN** an agent runs a `gh` subcommand the list doesn't name, or a `gh` extension
- **THEN** the command is refused, and the message says it isn't on the allow-list

#### Scenario: An alias
- **WHEN** an agent runs `gh alias set`, or a command through a `gh` alias
- **THEN** the command is refused

#### Scenario: An unlisted API write
- **WHEN** an agent sends a `gh api` write to an endpoint the list doesn't name
- **THEN** the command is refused

#### Scenario: A throwaway repository
- **WHEN** an agent creates `troupe-run/infra-probe-20261013`, `troupe-run/spike-x` or `troupe-run/bakeoff-x`, or
  writes anything to one, rulesets included
- **THEN** the command is allowed

#### Scenario: Deleting a probe repository
- **WHEN** an agent deletes `troupe-run/infra-probe-20261013`
- **THEN** the command is allowed

#### Scenario: Deleting or unarchiving a spike or bake-off record
- **WHEN** an agent deletes, archives or unarchives a `troupe-run/spike-*` or `troupe-run/bakeoff-*` repository
- **THEN** the command is refused, and the message says it is the owner's

#### Scenario: A mention isn't a command
- **WHEN** an agent's commit message, or a quoted word, mentions `gh pr merge --admin` or `gh auth token`
- **THEN** the command is allowed

#### Scenario: Asking for help
- **WHEN** an agent runs `gh`, one of `gh`'s own command groups, any words that aren't flags, and `--help` or `-h` as
  the last word, such as `gh pr --help`, `gh codespace -h`, `gh repo create myrepo --help` or `gh pr create --help`
- **THEN** the command goes ahead, whatever the command it asks about would be refused for

#### Scenario: A help flag that is another flag's value
- **WHEN** an agent runs a command where `--help` or `-h` follows a flag, such as
  `gh label create x --description --help`, so `gh` reads it as that flag's value and runs the command
- **THEN** the command is judged as the command it runs, here refused as owner-only

#### Scenario: Help for an extension or an alias
- **WHEN** an agent runs `gh <extension> --help`, `gh extension exec <name> --help` or `gh <alias> --help`,
  including `gh`'s own alias `co`
- **THEN** the command is refused as before, because `gh` runs the extension or alias, and passes it `--help`,
  rather than printing help

#### Scenario: Waiting for a pull request's events
- **WHEN** an agent runs `gh event listen --resource https://github.com/troupe-run/troupe/pull/<n> --event
  com.github.pull_request.state.changed.v1`, with or without `--timeout 30m`
- **THEN** the command is allowed, as a read, without a prompt

#### Scenario: Managing event subscriptions
- **WHEN** an agent runs `gh event subscription create`, `delete`, `list` or `view`
- **THEN** the command is refused, and the message says it isn't on the allow-list
