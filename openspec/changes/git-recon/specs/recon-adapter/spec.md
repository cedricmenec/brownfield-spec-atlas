## ADDED Requirements

### Requirement: Declared reconnaissance coverage (FR02, FR03)

The CLI SHALL normalize reconnaissance output for both reference stacks and explicitly declare partial coverage when upstream analysis is unavailable.

#### Scenario: Git-only reconnaissance

- **WHEN** the default Git/text adapter analyzes the pinned fixture
- **THEN** its output SHALL identify the adapter, source commit, declarations and limitations
