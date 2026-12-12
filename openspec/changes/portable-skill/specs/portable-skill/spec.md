## ADDED Requirements

### Requirement: Run from a single agent host (FR12, NFR07)

The skill SHALL describe a complete sequential workflow with portable instructions and reusable CLI commands and SHALL require no specific model provider.

#### Scenario: An Agent Skills host with a local CLI

- **WHEN** a host loads the installed skill
- **THEN** its instructions SHALL guide the host from authorized snapshot to local candidate review
