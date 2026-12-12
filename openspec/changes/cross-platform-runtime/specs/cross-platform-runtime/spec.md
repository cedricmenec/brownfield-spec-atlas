## ADDED Requirements

### Requirement: Preserve local budget limits across operating systems

The runtime SHALL serialize budget reservations on Windows, Linux and macOS and reject redirected or shared lock files.

#### Scenario: Concurrent reservations reach the cap

- **WHEN** more processes reserve work than the configured cap allows
- **THEN** the committed ledger SHALL record at most the allowed reservations

### Requirement: Validate an OpenSpec candidate through the Windows npm installation

The Windows runtime SHALL resolve the standard npm OpenSpec shim and use the pinned validator for a candidate.

#### Scenario: A local openspec.cmd path

- **WHEN** a caller supplies the path to the npm OpenSpec shim
- **THEN** BSA SHALL validate the candidate against the pinned OpenSpec version
