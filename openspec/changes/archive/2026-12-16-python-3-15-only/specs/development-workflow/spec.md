## MODIFIED Requirements

### Requirement: Guardrails behave the same on every platform
Every rule in this capability SHALL behave the same on Linux, macOS and Windows, and on every supported Python
version (spec: python-pin).

#### Scenario: The guardrail tests on each platform
- **WHEN** the guardrail tests run on Linux, macOS and Windows
- **THEN** they pass on each

#### Scenario: The guardrail tests on each supported Python version
- **WHEN** the guardrail tests run on each supported Python version (`docs/tool-versions.md`, "Supported Python";
  spec: python-pin), on each of Linux, macOS and Windows
- **THEN** they pass on each, and a pull request here can't merge until every one of those runs has passed
