## ADDED Requirements

### Requirement: Deny Git transports during source inspection

The local snapshot reader SHALL deny Git transports even if the caller has a different transport allowlist.

#### Scenario: An inherited configuration allows remote transports

- **WHEN** BSA runs Git plumbing against the source
- **THEN** the Git process SHALL receive an empty transport allowlist
