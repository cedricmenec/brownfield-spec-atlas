## Why

BSA-018 requires bounded repetition and honest usage when host cost is invisible (FR11, NFR03).

## What Changes

Track submission attempts and elapsed time, stop after one retry and surface an explicit partial state when quotas or telemetry prevent more work.

## Capabilities

- New: `run-quotas`
