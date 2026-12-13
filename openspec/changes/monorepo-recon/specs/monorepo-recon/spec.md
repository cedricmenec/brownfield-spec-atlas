## ADDED Requirements

### Requirement: Static package and JavaScript reconnaissance

BSA SHALL report bounded JavaScript export hints and associate eligible paths with manifests in the closest eligible ancestor directory.

#### Scenario: Repository with multiple packages

- **WHEN** a scoped snapshot contains eligible manifests and named JavaScript exports in nested packages
- **THEN** reconnaissance SHALL report the export line and reference the closest package's screened manifests
- **AND** unavailable declaration and package coverage SHALL remain explicit
