## ADDED Requirements

### Requirement: Complete file ledger (FR02, NFR01, NFR02)

Each tracked entry at the pinned revision SHALL have an explicit status and the inventory SHALL apply known path exclusions before reading blob contents.

#### Scenario: An excluded credential file

- **WHEN** a tracked path matches the credential exclusion policy
- **THEN** the ledger SHALL list it as ignored and the scanner SHALL skip its contents
