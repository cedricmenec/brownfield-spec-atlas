## ADDED Requirements

### Requirement: Independent export eligibility audit (FR07, FR08)

The audit SHALL revalidate anchors and prevent unsupported or contradicted requirements from being eligible for export.

#### Scenario: An incompatible static test

- **WHEN** independent review identifies a conflicting test at the pinned revision
- **THEN** the audit SHALL preserve both evidence sets and exclude the requirement from export
