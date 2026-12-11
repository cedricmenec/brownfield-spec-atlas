## ADDED Requirements

### Requirement: Screen and label host inputs (NFR01, NFR02, NFR08)

Source excerpts SHALL be bounded, screened and explicitly labeled untrusted. The workflow SHALL reject eligible-looking files when the configured credential screen detects a marker.

#### Scenario: An instruction in a source comment

- **WHEN** an eligible comment contains a request to execute a command
- **THEN** it SHALL remain untrusted data and the CLI SHALL execute only its fixed Git operation
