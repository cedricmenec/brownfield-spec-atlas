## ADDED Requirements

### Requirement: Bound host submissions (FR11, NFR03)

The CLI SHALL stop further submissions on configured limits and preserve prior results. When required cost telemetry is unavailable, the CLI SHALL stop with unknown cost.

#### Scenario: An opaque host

- **WHEN** a run requires cost telemetry and no trusted value is available
- **THEN** it SHALL refuse more work and show the cost as unknown
