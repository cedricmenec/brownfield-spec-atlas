# ADR-009 · Keep local files and the CLI

**Status** Accepted for BSA-201 at the workload measured in BSA-107.

At 420 small files and 80 prepared requirements across 20 packages, the median end-to-end static run took 3.93 s and created 0.86 MB of run artifacts. Writing those artifacts took 0.03 s. Removing the measured artifact writes altogether would save less than 1% of the median end-to-end time. Reopening and comparing a run took 0.47 s, including rereading pinned Git evidence. Inventory, architecture and candidate publication account for most of the measured wall time.

Retain Markdown, JSON and the CLI under ADR06. A database would add schema and migration work with a small measured opportunity in artifact writes. The benchmark consumed no model calls and used prepared observations. It gives no evidence that semantic retrieval would improve discovery. The current reader and unified diffs cover the tested audit workflow. No separate visualization or MCP transport was needed to complete it.

Revisit persistence if a representative authorized workload shows that concurrent writers or repeated cross-run queries are a material constraint. Revisit semantic retrieval if an independent blinded corpus exposes a measurable recall failure tied to candidate selection. Consider an MCP transport or additional visualization only after documenting an unmet host integration or review workflow, with completion time and failure rate on comparable inputs. Evaluate each option independently, using the same evidence checks and a documented maintenance cost.

[Measured scaling report](../benchmarks/bsa-107-scaling.md)
