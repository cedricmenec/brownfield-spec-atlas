# Brownfield Spec Atlas (BSA)

From source code to evidence-backed software specifications.

BSA discovers architecture, business capabilities, rules, scenarios and evidence from authorized Git source repositories, then produces candidate OpenSpec baselines. It does not infer approved business intent from source code alone.

**Status:** the local CLI and Agent Skill produce evidence-linked OpenSpec candidates. The independent host evaluation required for MVP acceptance is pending.

## Start here

- [Product dossier](docs/product-dossier.md): intent, requirements, architecture, benchmark design, decisions, acceptance criteria.
- [Execution runbook](docs/IMPLEMENT.md): full autonomous implementation of all 30 backlog items, including conditional extensions.
- [Backlog](backlog.yaml): canonical machine-readable task state (22 P0, 7 P1, 1 P2).
- [Progress](docs/progress.md): actual validations, decisions and blockers.
- [Agent instructions](AGENTS.md).

Start with the [installation and replay guide](skills/brownfield-spec-atlas/references/installation.md). The workflow uses local Git, Python 3.12+, Node.js 24 and OpenSpec 2.4.0. The CLI has no model-provider dependency.

Run the developer checks from an installed checkout:

```sh
python -m pip install . ruff==0.17.7
python -m ruff check .
OPENSPEC_TELEMETRY=0 npx --yes --package=@fission-ai/openspec@2.4.0 \
  -c 'BSA_OPENSPEC="$(command -v openspec)" python -m unittest discover -s tests -v'
OPENSPEC_TELEMETRY=0 npx --yes --package=@fission-ai/openspec@2.4.0 -- openspec validate --all --strict
```

The [coverage matrix](docs/requirements-coverage.md) and [fixture measurements](docs/benchmarks/bsa-020-evaluation.md) show which requirements are verified and which still need evidence.

## Safety and license

Analyze only authorized source snapshots, read-only by default. Never commit analyzed repositories, private extracted facts, secrets, or real customer data to this public project. No license has been selected here; public visibility alone is not an open-source license. Maintainer approval is required before adopting a license or incorporating third-party code.

