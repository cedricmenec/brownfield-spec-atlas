## ADDED Requirements

### Requirement: Review OpenSpec reconciliation before a pull request

BSA SHALL show candidate additions, conflicts and baseline documents absent from a candidate in a read-only comparison.

#### Scenario: An audited candidate overlaps with an existing baseline

- **WHEN** an audited run is compared to a local baseline commit
- **THEN** the CLI SHALL report a unified line diff and classify differences without applying them
- **AND** missing documents SHALL remain visible for explicit PR review
