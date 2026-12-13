## ADDED Requirements

### Requirement: Reproducible product checks (NFR07, FR12)

The repository SHALL provide lint, Python tests and OpenSpec product change validation through standard CI without requiring a target repository or model provider.

#### Scenario: Validate a clean checkout

- **WHEN** CI validates a checkout of the product
- **THEN** it SHALL run the pinned lint and OpenSpec checks and the Python test suite
