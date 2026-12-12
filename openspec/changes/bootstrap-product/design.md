## Context

The Python repository has an existing unittest suite and standard GitHub Actions workflow.

## Decisions

Retain unittest and install pinned Ruff and OpenSpec versions only for development checks. Keep OpenSpec changes under the repository root and keep candidate exports outside the product OpenSpec tree. FR12 remains a runtime delivery requirement for BSA-019.
