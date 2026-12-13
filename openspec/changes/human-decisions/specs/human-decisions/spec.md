## ADDED Requirements

### Requirement: Preserve attributable human decisions

BSA SHALL record the author, role, date, linked question, decision and verified source evidence separately from observations.

#### Scenario: An authorized reviewer changes a decision

- **WHEN** another decision is recorded for the same requirement
- **THEN** the CLI SHALL append the new answer and keep the previous entry available for audit
