## Why

BSA-016 requires restarting an interrupted task without reusing stale state (FR10, NFR04, NFR05).

## What Changes

Bind task results to validated inventory and atomically record accepted outputs.

## Capabilities

- New: `resumable-tasks`
