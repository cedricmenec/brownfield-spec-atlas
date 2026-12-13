# ADR-004 · Use Git, the host agent and OpenSpec for M1

BSA-003 · Accepted for the MVP. Revisit after a comparable evaluation with approved telemetry.

Use Git plumbing and bounded text inputs for reconnaissance, the existing host agent for sequential discovery and review, and OpenSpec for syntax validation. Reuse the DiUS workflow concepts of reconnaissance, synthesis and a separate review phase. Keep the implementation and artifacts original.

Spec-gen produced useful static reconnaissance in both trials, but initialization and analysis create files inside the source checkout. Its npm release was withdrawn, and its generation path introduces a provider requirement. A wrapper with sanitized disposable snapshots could be reconsidered if a measured quality gain justifies its dependency and maintenance cost.

DiUS code-only documents a workflow, a provenance convention and a write contract. That contract defaults to an output within the source and includes root-file exceptions. Its documented onboarding output still needs an evidence resolver and OpenSpec exporter to meet the BSA contract. Composition inherits both integration costs. The [spike report](../benchmarks/bsa-003-reuse.md) records measured results and comparisons that remain unrun.
