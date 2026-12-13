## ADDED Requirements

### Requirement: Candidate OpenSpec format (FR07, FR09)

The renderer SHALL emit OpenSpec-compatible requirement and scenario documents and SHALL exclude requirements that rely on inferred, unknown or contradicted claims.

#### Scenario: A requirement depends on an inferred claim

- **WHEN** a rendering input marks that claim inferred
- **THEN** the resulting candidate SHALL omit that requirement
