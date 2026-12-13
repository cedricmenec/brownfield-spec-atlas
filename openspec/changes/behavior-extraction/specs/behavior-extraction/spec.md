## ADDED Requirements

### Requirement: Trace scenario variants (FR05, FR06)

Each submitted behavior SHALL belong to a known capability and SHALL carry a verifiable evidence anchor for each scenario.

#### Scenario: An alternate path and its outcome

- **WHEN** the host submits a valid alternate scenario with its own evidence range
- **THEN** the CLI SHALL preserve that scenario and mark its requirement pending audit
