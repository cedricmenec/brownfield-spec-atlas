## ADDED Requirements

### Requirement: Audit architecture observations (FR03, FR06)

The command SHALL link observed declarations to Git evidence and mark unobserved areas unknown.

#### Scenario: An undeclared deployment

- **WHEN** reconnaissance finds no deployment declaration
- **THEN** the architecture view SHALL show deployment as unknown
