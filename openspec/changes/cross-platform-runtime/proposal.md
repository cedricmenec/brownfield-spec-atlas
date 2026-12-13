## Why

GitHub issue #34 is a P0 portability defect. On Windows the evaluator cannot import the budget module, and the launcher must support the OpenSpec npm shim.

## What Changes

- Use local operating-system locks across Windows, Linux and macOS.
- Validate the OpenSpec npm entry point and exercise the complete offline workflow on Python 3.12 through 3.14.

## Capabilities

- New: `cross-platform-runtime`
