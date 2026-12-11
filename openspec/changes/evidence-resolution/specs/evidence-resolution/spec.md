## ADDED Requirements

### Requirement: Resolve evidence references at the pinned commit (FR06, NFR04)

The resolver SHALL verify the commit, eligible path, blob object, line bounds, excerpt hash and identifier of each evidence reference.

#### Scenario: An incorrect excerpt hash

- **WHEN** a reference identifies a valid path and line range but its excerpt hash differs
- **THEN** verification SHALL reject it
