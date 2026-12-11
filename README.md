# Brownfield Spec Atlas (BSA)

From source code to evidence-backed software specifications.

BSA discovers architecture, business capabilities, rules, scenarios and evidence from authorized Git source repositories, then produces candidate OpenSpec baselines. It does not infer approved business intent from source code alone.

**Status:** bootstrap only. No implemented analysis runtime, measured performance, or claimed parity.

## Start here

- [Product dossier](docs/product-dossier.md): intent, requirements, architecture, benchmark design, decisions, acceptance criteria.
- [Execution runbook](docs/IMPLEMENT.md): full autonomous implementation of all 30 backlog items, including conditional extensions.
- [Backlog](backlog.yaml): canonical machine-readable task state (22 P0, 7 P1, 1 P2).
- [Progress](docs/progress.md): actual validations, decisions and blockers.
- [Agent instructions](AGENTS.md).

Development bootstrap checks: `python -m unittest discover -s tests -v`. Python 3.12+ proposed. Install additional dependencies only after the reuse spike. No API credentials required for bootstrap checks.

## Safety and license

Analyze only authorized source snapshots, read-only by default. Never commit analyzed repositories, private extracted facts, secrets, or real customer data to this public project. No license has been selected here; public visibility alone is not an open-source license. Maintainer approval is required before adopting a license or incorporating third-party code.

