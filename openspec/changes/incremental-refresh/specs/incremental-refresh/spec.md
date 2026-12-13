## ADDED Requirements

### Requirement: Report impacted observations without modifying prior decisions

A refresh SHALL report impacted evidence and dependents when a pinned source blob changes and SHALL leave historical artifacts intact.

#### Scenario: A symbol changes after review

- **WHEN** the affected blob differs in the target revision
- **THEN** the CLI SHALL report a proposal covering the impacted evidence and requirements
