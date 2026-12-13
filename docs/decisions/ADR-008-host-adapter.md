# ADR-008 · Retain the host exchange

**Status** Accepted for BSA-105.

The product's `next` and `submit` exchange has a normalized JSON contract, immutable Git references and measured submission, retry and elapsed-time limits. Unknown provider usage remains unknown, and the cost-required mode refuses submissions. The offline release replay passed from a clean installation. The existing fake-host tests exercise the normal exchange, validation, rejection of duplicates and quota exhaustion.

Three real campaigns exercised the separate evaluation provider over the same fixtures, with a recorded estimated USD cost and checkpointed receipts. This establishes that programmatic provider access is available where needed for the benchmark. The Windows startup incident exposed a portability defect, since fixed, rather than a need for a second product workflow.

Keep the provider scoped to the benchmark and reuse the native sequential host for product runs. Reconsider if an authorized unattended product run cannot complete via the existing exchange or needs provider cost enforcement the host does not expose. Require a reproducible workload and a measured improvement before adding runtime credentials or a second execution path.

Evidence is recorded in [the release candidate review](../release-candidate.md) and [the three-campaign report](../benchmarks/bsa-020-three-campaigns.md).
