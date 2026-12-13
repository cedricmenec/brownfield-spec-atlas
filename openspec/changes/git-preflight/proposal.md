## Why

BSA-005 establishes the local read-only snapshot boundary for FR01 and NFR01.

## What Changes

Introduce the init command with an explicit input repository, fixed commit, exclusions and separate run directory.

## Capabilities

- New: `local-snapshot`

## Impact

Local CLI and Git only. The caller selects an authorized repository.
