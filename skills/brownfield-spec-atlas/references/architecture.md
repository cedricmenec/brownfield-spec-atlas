# Architecture reconnaissance

1. Run `bsa init --repo <authorized-source> --ref <commit> --out <new-run-directory>`.
2. Run `bsa inventory --run <run-directory>`. Respect the ignored paths and review the scope ledger.
3. Run `bsa architecture --run <run-directory>`. Review `architecture.json`. Its component map links declaration observations to Git evidence and its Mermaid diagram shows snapshot membership.
4. Distinguish observed code declarations, candidate interfaces and unknown context, data, integration and deployment details. A named handler does not establish a deployed route. A path is a lead for review. Keep suspected boundaries, external systems and runtime topology explicit as hypotheses or unknowns.
