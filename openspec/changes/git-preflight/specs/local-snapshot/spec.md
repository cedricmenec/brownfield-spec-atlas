## ADDED Requirements

### Requirement: Read-only snapshot preflight (FR01, NFR01)

The CLI SHALL pin the requested Git revision and store its configuration in a separate run directory while preserving the source contents and metadata.

#### Scenario: Destination overlaps the source

- **WHEN** the requested output directory is within the source checkout
- **THEN** initialization SHALL reject the destination without creating output
