# BSA-021 · MVP architecture and threat assessment

## Architecture and trust boundaries

The CLI reads a pinned Git snapshot through fixed plumbing commands. Inventory narrows eligible paths before evidence is resolved. An explicit host supplies domain hypotheses, observations and independent audit decisions. The CLI writes state, audit and candidate files in a separate run directory. OpenSpec validates a staged candidate locally. The benchmark runner invokes a configured model separately with synthetic data; ordinary CLI and demo commands do not call a model.

The repository contents, including code comments, tests, documents, and paths, are data. The operating system, Git executable, chosen OpenSpec installation, current user and private run directory are trusted. Use an ordinary repository with local Git metadata. Do not select a working directory another actor can mutate during analysis. Candidate exports require maintainers to review and publish them.

| Threat | Control and verification | Residual risk |
| --- | --- | --- |
| Source execution or network access | Fixed read-only plumbing, no hooks or maintenance, disabled lazy fetch and explicit empty transport allowlist. Snapshot regression checks verify the environment and unchanged source. | A compromised Git binary or hostile local Git metadata exceeds this model. Use isolated execution and an authorized clean clone. |
| Path redirection or overwrite | Reject traversal, symlinks, Windows reparse points, source/output overlap and Git alternates. Evidence uses pinned object hashes and exact ranges. Staged publication and atomic writes preserve existing output. | A writable directory shared with an adversary is outside the locking and path model. |
| Secret or personal data exposed to a host | Scope exclusions precede reads. Text and payload limits, credential-pattern checks and synthetic canary tests constrain the supported path. | Pattern checks cannot certify arbitrary code or detect all personal data. Approve scope and provider handling separately. |
| Instructions in analyzed source | Excerpts are labeled untrusted, source text has no authority over commands, and hosts are instructed to use bounded BSA entry points. Tests exercise an inert adversarial comment. | The host must enforce its own tool and instruction boundaries. |
| Unfounded or contradictory requirements | Git references are resolved again, audit records include counterexamples, and pending or contradicted items cannot qualify. BSA-020 also requires independent adjudication for non-golden additions. | Evidence resolution alone does not establish semantic truth. Findings remain candidate material. |
| Interrupted or concurrent work | Config and input hashes, atomic results, native file locks and quota checks. Tests verify conflicting reservations and resumed evaluator receipts. | Power-loss durability and shared network filesystem locking remain unverified. |
| Provider cost or retry amplification | The synthetic benchmark uses fixed models, per-request reserves, a cap and one bounded correction. Uncertain receipts do not permit retry. | Published rates and project policy must be checked before a paid run. The ordinary CLI cannot observe arbitrary host expense. |

## Maintainability and verification

The CLI, snapshot adapter, evidence resolver, audit and renderer are separate Python modules with a packaged schema and portable skill. The design has no long-running server, model credential requirement for local operation, or external database. Review changes through small acceptance tests and pinned OpenSpec format validation.

Use the [README demo](../README.md#try-the-offline-demo) after a clean install from the published checkout. The CI matrix covers Windows, Linux and macOS with Python 3.12 through 3.14. For output quality, the [independently adjudicated benchmark](benchmarks/bsa-020-three-campaigns.md#validation-finale-adr-005) passed the approved corpus without replacing its historical reports. These checks cover the tested scope. They do not certify arbitrary source repositories or authorize deployment.
