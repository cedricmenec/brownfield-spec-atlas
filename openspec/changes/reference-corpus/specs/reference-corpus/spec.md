## ADDED Requirements

### Requirement: Independent golden corpus (FR05, NFR06)

The evaluation SHALL use versioned synthetic fixtures and a separate holdout with evidence-linked expected scenarios and negative cases.

#### Scenario: Prepare source snapshots

- **WHEN** an evaluation prepares a synthetic fixture
- **THEN** the source snapshot SHALL exclude the independently authored golden annotations
