# Product specifications

This directory is reserved for the specifications of Brownfield Spec Atlas itself. BSA-001 must initialize the compatible OpenSpec CLI/version and create product changes from the dossier, with traceability to FR/NFR IDs. Do not pretend a requirement is already implemented. Candidate specs from analyzed repositories live in isolated run output directories, never here.

Use Node.js 24 and run the same pinned validator as CI:

```sh
OPENSPEC_TELEMETRY=0 npx --yes --package=@fission-ai/openspec@2.4.0 -- openspec validate --all --strict
```
