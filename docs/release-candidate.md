# Brownfield Spec Atlas 0.1.0rc1

The MVP release candidate is prepared for review in PR #33. A local Git tag identifies the candidate. This task does not publish to a registry, push the tag, merge the PR or deploy anything.

| Component | Version or configuration |
| --- | --- |
| Python distribution | `0.1.0rc1` |
| Python validation matrix | 3.12, 3.13, 3.14 on Linux, macOS and Windows |
| Node.js for OpenSpec | 24 |
| OpenSpec | 2.4.0 |
| JSON Schema validator | jsonschema 4.26.0 |
| Ruff in CI | 0.17.7 |
| Artifact schema | Version 1 |
| Evaluation | ADR-005, Luna/Luna default with original configurations retained in historical ledgers |

## MVP acceptance evidence

- The [requirements matrix](requirements-coverage.md) maps FR01–FR12 and NFR01–NFR08 to executable checks and limitations.
- The [benchmark](benchmarks/bsa-020-three-campaigns.md#validation-finale-adr-005) reports 36/36 semantic precision, 32/32 golden recall and six valid OpenSpec outputs. The historical golden measure stays at 32/36.
- The [threat assessment](threat-assessment.md) gives the supported threat model and residual risks.
- Clean-clone installation, offline demo, test suite and the [cross-platform CI review](https://github.com/cedricmenec/brownfield-spec-atlas/actions/runs/49142739088) passed.
- The [changelog](../CHANGELOG.md) enumerates delivered capabilities. The [backlog](../backlog.yaml) continues to track M5 extensions.

To reproduce the candidate build, run `python -m pip wheel --no-deps . --wheel-dir <local-directory>` from the checked-out source and run the [README checks](../README.md#start-here). BSA does not certify arbitrary source repositories. Review the evidence and scope before reusing a generated candidate.
