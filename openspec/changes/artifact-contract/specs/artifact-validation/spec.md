## ADDED Requirements

### Requirement: Integrity of versioned artifacts (FR06, FR07, NFR04)

The CLI SHALL reject bundles with unknown statuses, unresolved claim, evidence or task references, or colliding record identifiers.

#### Scenario: An unresolved evidence ID

- **WHEN** a claim refers to an evidence ID absent from its bundle
- **THEN** artifact validation SHALL fail
