## ADDED Requirements

### Requirement: Validate submitted host observations (FR05, FR06, FR12)

The CLI SHALL accept a host observation only when its referenced lines resolve within the task's assigned scope.

#### Scenario: An incomplete host response

- **WHEN** a result omits the evidence range
- **THEN** submission SHALL fail and the task SHALL remain pending
