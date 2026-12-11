# Requirements coverage at the M4 checkpoint

The links describe observed tests and implementation coverage. Planned work and limitations are tracked in [backlog.yaml](../backlog.yaml). This is a checkpoint before release acceptance.

| Requirement | Evidence or gate |
| --- | --- |
| FR01 | BSA-005. Preflight pins the commit and rejects invalid refs and overlapping outputs. `test_snapshot.py`. |
| FR02 | BSA-006, BSA-010. A and B inventory denominators, exclusion before blob read, normalized declarations and partial fallback. `test_inventory.py`. |
| FR03 | BSA-011, BSA-015. Resolved component declarations, candidate architecture and explicit unknown areas. `test_inventory.py`, `test_snapshot.py`. |
| FR04 | BSA-012, BSA-015. Domain hypotheses with actors, glossary and resolved anchors. `test_inventory.py`, `test_snapshot.py`. |
| FR05 | BSA-008, BSA-013, BSA-020. Prepared nominal, alternate and error paths pass. Independent discovery quality awaits the evaluation. |
| FR06 | BSA-004, BSA-007, BSA-014. Bundles reject missing refs and altered evidence; staged candidate refs resolve at the selected SHA. `test_artifacts.py`, `test_extraction.py`, `test_snapshot.py`. |
| FR07 | BSA-009, BSA-014. Inferred, unknown and contradicted claims and unreviewed requirements stay out of eligible export. `test_render.py`, `test_extraction.py`. |
| FR08 | BSA-014. Independent reviewer input, counterexamples and open questions. Static conflicting fixture covered; semantic reviewer effectiveness remains subject to real eval. |
| FR09 | BSA-009, BSA-015. OpenSpec 2.4.0 validates generated candidate; candidate destination is protected from overwrite. `test_render.py`, `test_snapshot.py`. |
| FR10 | BSA-016. Input hash, inventory prerequisite and interrupted submission replay. `test_snapshot.py`. |
| FR11 | BSA-015, BSA-018. Partial report, tracked-file coverage, questions, bounded attempts and null cost for opaque use. `test_snapshot.py`. |
| FR12 | BSA-019. Official Agent Skills validator and provider-free CLI replay. [Installation](../skills/brownfield-spec-atlas/references/installation.md). |
| FR13 | BSA-101 and BSA-106. Gated by MVP acceptance. |
| FR14 | BSA-102. Gated by MVP acceptance. |
| FR15 | BSA-104. Gated by MVP acceptance. |
| NFR01 | BSA-005, BSA-017. Static Git plumbing and invalid path, symlink, traversal and source-write checks. `test_snapshot.py`. |
| NFR02 | BSA-006, BSA-017. Path filters, bounded text and synthetic canary. PII identification outside the supported screening patterns requires a human scope decision. |
| NFR03 | BSA-018. Local next/submit caps and retry checks. No external model call from BSA; separate host execution requires independent controls. |
| NFR04 | BSA-004, BSA-007 and BSA-016. Canonical IDs, hashes, versioned schema and pinned Git revision. |
| NFR05 | BSA-015 and BSA-016. Staged publication and tested submission interruption. No power-loss durability claim. |
| NFR06 | BSA-002 and blocked BSA-020. [Replay and baseline results](benchmarks/bsa-020-evaluation.md) are available. Independent quality gates remain open. |
| NFR07 | BSA-001 and BSA-019. Local CLI, Markdown/JSON and standard CI. |
| NFR08 | BSA-017. Explicit host trust labeling, constrained data access and no execution of an adversarial source comment. The host must enforce the skill policy. |
