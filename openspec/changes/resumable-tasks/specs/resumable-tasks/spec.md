## ADDED Requirements

### Requirement: Resume an interrupted run (FR10, NFR04, NFR05)

A validated result SHALL be reused only when its input and dependencies match the current run.

#### Scenario: An interrupted submission

- **WHEN** a process stops before atomically recording a result
- **THEN** the task SHALL remain pending and available after restart
