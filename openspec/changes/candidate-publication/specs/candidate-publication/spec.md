## ADDED Requirements

### Requirement: Publish an auditable candidate (FR03, FR04, FR09, FR11)

The publisher SHALL verify source references, validate the staged OpenSpec documents and preserve any existing candidate.

#### Scenario: An existing candidate directory

- **WHEN** a publication targets a run with an existing candidate
- **THEN** the CLI SHALL refuse to overwrite it
