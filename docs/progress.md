# Implementation progress

## Bootstrap

- Product dossier imported and stripped of private workspace references.
- All 30 tasks initialized to todo; bootstrap is not proof of implementation.
- P0: 0/22 done; P1: 0/7 done; P2: 0/1 done.
- Next: BSA-001 (validate scaffold and initialize product OpenSpec, CI/lint). Then BSA-002 fixtures and BSA-003 reuse spike.
- Bootstrap GitHub Actions run [48896908046](https://github.com/cedricmenec/brownfield-spec-atlas/actions/runs/48896908046) completed successfully on commit `ac64473a0b5754353417a6b924dfef12f9db1115` (compileall and unittest bootstrap workflow). No upstream benchmark or model eval has been performed; BSA-001 remains todo pending full acceptance.
- GitHub Issues: 30 unique open issues correspond to canonical backlog IDs; two duplicate issues were closed. Backlog.yaml remains the execution source of truth; close the corresponding issue only when acceptance evidence is available and permissions allow.

## Task log template

### BSA-XXX
- Status:
- Change:
- Commands and actual results:
- Acceptance evidence:
- Commit / diff:
- Limitations or blocker:
- Next eligible task:

### BSA-001

- Done in `319a1f8`. Initialized OpenSpec 2.4.0 for product changes and pinned Ruff 0.17.7 in CI.
- Local Ruff, compileall, 3 unittest tests and strict OpenSpec validation passed. Tracked file and Git tree review found no key files or embedded target repository.
- [GitHub Actions 48897688877](https://github.com/cedricmenec/brownfield-spec-atlas/actions/runs/48897688877) passed the same checks.
- Current count after this task is P0 1/22, P1 0/7, P2 0/1. Next is BSA-002.

### BSA-002

- Done in `f3eba67`. Added synthetic TypeScript invitations, Python orders and a separate reservation holdout. Golden annotations live outside the input directories.
- Ruff, 4 unittest tests and strict validation of 2 OpenSpec changes passed. Corpus assertions check 16 scenario IDs and evidence ranges, the obsolete comment, the contradictory test and the synthetic secret canary. The contradictory test is fixture data.
- Current count after this task is P0 2/22, P1 0/7, P2 0/1. Next is BSA-003.

### BSA-003

- Done in `73cfc1d` under the acceptance clause permitting a documented fallback. The receiver check was actual pinned Spec-gen static analysis on A and B. Provider-based generation and the end-to-end DiUS and composition trials were unrun for the reasons in the [spike report](benchmarks/bsa-003-reuse.md).
- [ADR-004](decisions/ADR-004-reuse.md) selects Git/text and the sequential host workflow. The procurement and full quality comparison remain outside this result.
- Current count after this task is P0 3/22, P1 0/7, P2 0/1. Next is BSA-004.

### BSA-004

- Done in `ac891f7`. Uses packaged JSON Schema 2020-12 via jsonschema 4.26.0, canonical SHA-256 IDs and local cross-record integrity checks. Git blob resolution and export eligibility are later gates.
- `python -m pip install .`, `python -m unittest discover -s tests -v` (6 passed including 9 invalid mutations), `python -m ruff check .`, and OpenSpec 2.4.0 `validate --all --strict` (3 changes) passed.
- Current count after this task is P0 4/22, P1 0/7, P2 0/1. Next is BSA-005.

### BSA-005

- Done in `7376fad`. Installed `bsa init` pinned fixture A and created its local run config. Requires an ordinary local Git root; shared object stores and linked worktrees are unsupported.
- Ruff, 8 unittest tests and 4 strict OpenSpec changes passed. Includes invalid ref, overlap/symlink rejection, idempotent init, config mismatch, and before/after source bytes including Git metadata.
- Current count after this task is P0 5/22, P1 0/7, P2 0/1. Next is BSA-006, then BSA-007; both depend on this preflight.

### BSA-006

- Done in `1755abe`. `bsa inventory` writes metadata and scope status from the pinned revision without copying blobs to output. Eligible files are partial until semantic analysis.
- Ruff, 9 unittest tests and 5 strict OpenSpec changes passed. A counted 1 eligible and 1 excluded before blob read; B counted 2 eligible, 0 excluded. Both CLI artifacts were verified. Untracked files were ignored.
- Current count after this task is P0 6/22, P1 0/7, P2 0/1. Next is BSA-007.

### BSA-007

- Done in `3fb2cbb`. Evidence references pin commit, blob, path and exact line bytes. Resolution respects scope and emits hashes without excerpts.
- Ruff, 10 unittest tests and 6 strict OpenSpec changes passed. Changed worktree bytes did not affect resolution. Wrong commit, path, lines, blob/excerpt hash and ID were rejected.
- Current count after this task is P0 7/22, P1 0/7, P2 0/1. Next is BSA-008, the first host-agent exchange.

### BSA-008

- Done in `b5ae92e`. The sequential host exchange returns one task per eligible file, accepts one bounded observation and verifies the stored bundle against the pinned source.
- Ruff, 11 unittest tests and 7 strict OpenSpec changes passed. A simulated host produced a verifiable claim; an incomplete or duplicate result was refused without changing the source.
- Current count after this task is P0 8/22, P1 0/7, P2 0/1. Next is BSA-009. The exchange is intentionally minimal; audit, richer results and recovery are later tasks.

### BSA-009

- Done in `3382765`. The renderer emits OpenSpec Markdown grouped by capability. The separate publisher will enforce audit and evidence gates.
- Ruff, 13 unittest tests and 8 strict product changes passed. The pinned OpenSpec 2.4.0 CLI passed a generated candidate in a fresh temporary tree. Inferred, unknown and contradicted claims were excluded.
- Current count after this task is P0 9/22, P1 0/7, P2 0/1. Next is BSA-010.

### BSA-010

- Done in `2cc5e16`. Uses Python AST and TypeScript text hints on eligible Git blobs; upstream is disabled by ADR-004.
- Ruff, 13 unittest tests and 9 strict OpenSpec changes passed. Both fixtures emitted the expected language, declaration and explicit partial Git/text coverage.
- Current count after this task is P0 10/22, P1 0/7, P2 0/1. Next is BSA-011.

### BSA-011

- Done in `63fec18`. Adds bsa architecture and the first Agent Skill reference. The diagram depicts snapshot membership; deployment and integration remain explicitly unknown until supported.
- Ruff, 13 unittest tests and 10 strict OpenSpec changes passed. Both reference architectures resolved every interface evidence ID, produced Mermaid component views and declared unknown deployment.
- Current count after this task is P0 11/22, P1 0/7, P2 0/1. Next is BSA-012.

### BSA-012

- Done in `2d76e0c`. Adds bsa domain and a skill reference for capability, actor and glossary proposals. Semantic proposals come from the host agent.
- Ruff, 13 unittest tests and 11 strict OpenSpec changes passed. The two host proposals aligned with the tenant invitation and order lifecycle fixture domains, resolved anchors and preserved hypothesis status.
- Current count after this task is P0 12/22, P1 0/7, P2 0/1. Next is BSA-013.

### BSA-013

- Done in `941a6de`. Adds bsa extract and keeps all requirements pending independent audit.
- Ruff, 14 unittest tests and 12 strict OpenSpec changes passed. Prepared fixture inputs preserved all 12 A/B golden scenario anchors and outcomes, including critical errors and alternate paths. This contract check does not measure miner quality.
- Current count after this task is P0 13/22, P1 0/7, P2 0/1. Next is BSA-014.

### BSA-014

- Done in `b3ad71d`. Adds bsa audit. An independent host decision is required and all evidence is re-resolved.
- Ruff, 14 unittest tests and 13 strict OpenSpec changes passed. Tests excluded an obsolete comment and a contradictory static test, preserved the counterexample, and rejected an altered excerpt hash.
- Current count after this task is P0 14/22, P1 0/7, P2 0/1. Next is BSA-015.

### BSA-015

- Done in `ffe3947`. Adds bsa export with staged publication and a partial-run report.
- Ruff, 15 unittest tests and 14 strict OpenSpec changes passed. The CLI integration generated a candidate accepted by OpenSpec 2.4.0, resolved its evidence index link, refused overwrite and preserved source.
- Current count after this task is P0 15/22, P1 0/7, P2 0/1. Next is BSA-016.

### BSA-016

- Done in `4f58eb8`. Task results now bind to inventory and configuration. Commit uses first-writer-wins local file semantics. Existing runs made before this contract may need a fresh run directory.
- Ruff, 16 unittest tests and 15 strict OpenSpec changes passed. An injected interruption left the task pending; after a valid submission it was skipped, and a modified input hash failed closed.
- Current count after this task is P0 16/22, P1 0/7, P2 0/1. Next is BSA-017.

### BSA-017

- Done in `080390b`. Adds bsa excerpt with explicitly untrusted text and conservative secret screening, plus a bounded host payload contract.
- Ruff, 17 unittest tests and 16 strict OpenSpec changes passed. The adversarial test exercised a synthetic inline secret, oversized blob, symlink, traversal and an inert source instruction. The canary did not enter logs or artifacts.
- Current count after this task is P0 17/22, P1 0/7, P2 0/1. Next is BSA-018.

### BSA-018

- Done in `cee8299`. Tracks local next/submit attempts under a POSIX lock. No provider calls or cost estimates. Rich discovery steps are bounded separately by payload size.
- Ruff, 19 unittest tests and 17 strict OpenSpec changes passed. Tests exercised the known submission cap, one retry, and a conservative stop with cost reported null.
- Current count after this task is P0 18/22, P1 0/7, P2 0/1. Next is BSA-019.

### BSA-019

- Done in `1eadd12`. Adds portable installation, sequential workflow instructions and a replay using the public CLI.
- The official skills-ref validator at 83021e2be457a9b6679148719c1f6074f0ad975e accepted the skill. The provider-free demo exported one validated candidate; Ruff, 19 tests and 18 strict product changes passed.
- Current count after this task is P0 19/22, P1 0/7, P2 0/1. Next is BSA-020.

### BSA-020

- Blocked after partial delivery in `b95193b`. Three real local runs each on A, B and holdout validated candidate OpenSpec, resolved 16 prepared scenarios per repetition and left source intact. The preliminary lexical baseline and all nine raw measurements are in the [report](benchmarks/bsa-020-evaluation.md). Prepared replay is not independent model evidence.
- The independent trial failed before completion with a read-only filesystem, then automatic review denied escalation due to possible external API cost without explicit authorization. No completed output or measured token/cost data from that attempted trial.
- P0 19/22 done, 1 blocked, 2 gated. P1 0/7 and P2 0/1 done. Backlog entries still todo remain gated by BSA-020 or BSA-022.

## Resume checkpoint

Use branch `bsa/implementation` and [draft PR #33](https://github.com/cedricmenec/brownfield-spec-atlas/pull/33). Read the six repository references, then reproduce the CI checks and review the [requirement coverage](requirements-coverage.md). Preserve golden annotations. Resume BSA-020 with a fresh approved independent evaluator scoped to synthetic fixture excerpts, no golden access for extraction, bounded repetitions and an independent reviewer. Reproduce the provider-free benchmark with `scripts/evaluate.py` and keep replay and independent trial results separate. When the measured MVP gates pass, complete BSA-021, BSA-022 and eligible M5 tasks in dependency order. Do not merge this PR.

### BSA-020 · Budget authorization and local runner

- The user authorized external inference within USD 5. Codex diagnostic with stdin closed pinpointed the protected SQLite state path; startup succeeds through the approved wrapper. Both unauthenticated API connectivity probes returned Cloud CONNECT 403, including the approved probe. No API binding was present. No inference was dispatched.
- Added a reproducible local runner with two blind repetitions, source-only stateless extraction without tools, frozen hashes, independent review, gold scoring, validated candidates and a 12-call ceiling. The full-context cost reservation at documented rates is USD 0.259896. The new tests use a fake provider and the real pinned OpenSpec validator.
- Status remains blocked, because blinded precision, recall and model usage have not been measured. Resume using the [local commands](benchmarks/bsa-020-evaluation.md#commands) or an approved runtime with the corresponding endpoint and credential. The downstream MVP gate remains open.
- CI compiles fixture Python files before testing. Its first run exposed an accidental attempt to copy `__pycache__` into the synthetic snapshot. The fixture copier now selects the explicit corpus files and ignores generated or untracked neighbors. A clean run uses the same compile-then-test sequence as CI.

### P0 portability correction · GitHub #34

Audited the tracked Python modules, runners and tests for OS-specific imports, open flags, process arguments, paths, line endings and filesystem primitives. The Unix-only budget import is platform-gated. Windows uses a native byte-range lock with reparse-point protection and validates OpenSpec through the standard npm installation. The existing atomic same-filesystem writes retain hard-link semantics. The fixture launcher replaces the Unix hook path with an empty directory, and trusted temporary paths are resolved before use on macOS. See the [PowerShell procedure](benchmarks/bsa-020-windows.md). No model requests are involved in the corrective tests.
- The macOS CI uncovered asynchronous Git maintenance immediately after fixture commits. Disabled automatic maintenance for synthetic fixture creation and read-only Git plumbing so the integrity check can detect actual changes without the fixture's own maintenance racing it.

### BSA-020 · P0 review and checkpoint robustness

- Reproduced the reported B fixture defect with prediction 2 marked `match` and a null golden ID. Strict Structured Outputs plus Python checks now distinguish missing or unknown IDs, duplicated claims or indexes, and evidence failures. A single targeted independent correction is allowed per trial and produces a separate artifact.
- A deterministic mock replay reconstructed the reported eight-call legacy checkpoint. All six extractions and both reviews were reused and verified. Only the invalid B decision and four pending reviews needed simulated calls. Tests also exercised duplicate and unknown golden references, exhausted correction, altered predictions and interrupted receipt writes.
- Ran Ruff, the full unittest suite (33 passed), compileall and pinned strict OpenSpec validation. No real API call was made. BSA-020 remains open for measured results. Golden fixtures, thresholds, model and independent extraction remain unchanged.

### BSA-020 · Windows reference and controlled extractor comparison

- Independent reference reported by the user. Exit 3 with precision 26/31 (83.87%) and recall 26/32 (81.25%). OpenSpec 6/6, source integrity and status coverage 100%, 13 API calls and USD 0.004938 estimated. The gate remains blocked on precision.
- B accounts for the unmatched predictions and golden scenarios. The local raw artifacts are unavailable in Cloud. Offline triage distinguishes the known review protocol error, evidence incompatibilities and cases needing semantic review.
- Added separate pinned models and rates, preflight reservation, checkpoint configuration and offline comparison. The proposed GPT-4.1 mini extractor keeps the original evaluator, prompts, corpus and gates. Its full reservation is USD 2.813400. The comparison and exact PowerShell steps are in the [benchmark report](benchmarks/bsa-020-reference-windows.md).

- The user selected GPT-6 Luna for the comparative extractor. Added its published Chat Completions ID, standard and long-context pricing and reasoning-disabled sampling option. The comparative reservation is USD 1.384728. The reference model and metrics gate remain unchanged, and the guide now checks project availability before inference.

- Added a third, review-only Luna campaign that verifies and reuses the second campaign's six frozen extractions. It keeps paid reviews and inherited provenance separate, reports golden and supported-extra precision separately, and compares fixture B decisions between evaluators. The independent inputs, golden and scoring gate are unchanged. Commands and budget are in [the PowerShell guide](benchmarks/bsa-020-luna-reevaluation.md). No paid API request was issued from Cloud.

- Third campaign reported by user: Luna/Luna on the exact frozen Luna extractions, with zero re-extractions. Golden 32/36 precision (88.89%) and 32/32 recall, one additional supported observation (33/36 exploratory precision), zero evidence mismatches, OpenSpec 6/6, source integrity 100%, USD 0.002253 review estimate, exit 3. Details for campaign 2 remain in the user's local artifacts. BSA-020 remains open.
- Prepared an explicit paired evaluator comparison and offline adjudication with independently approved extra observations validated in separate OpenSpec previews. [ADR-005](decisions/ADR-005-semantic-precision.md) proposes the revised metric and a new independent corpus. Official scoring and the default models are unchanged pending approval.

- ADR-005 approved on 2026-12-13. New campaigns default to Luna/Luna; historical checkpoints retain their models. The official offline gate uses adjudicated semantic precision ≥ 90%, golden recall ≥ 80%, coverage, integrity and OpenSpec. The reported third run does not yet include independently adjudicated proof for its additional behavior. Its raw artifacts are unavailable in Cloud. BSA-020 remains blocked on that evidence; BSA-021/BSA-107 and all remaining work depend on the gate.

- Closed BSA-020 after the supplied Windows archive replayed successfully with `scripts.adjudicate_evaluation --finalize` on the gate implementation at `efb7ade`. Static adjudication confirmed two distinct non-golden branches of fixture B in each repetition. Final precision 36/36 and golden recall 32/32, all six OpenSpec validations, inventory coverage and integrity passed. No new provider calls. P0 20/22. BSA-021 is next.
- BSA-021 completed on `70230d5`. Installed from a fresh clone using `python -m pip install . ruff==0.17.7`. Ruff, compileall, 47 unittest tests, 21 pinned strict OpenSpec changes and the offline candidate demo passed. All nine matrix jobs passed in [GitHub Actions 49142739088](https://github.com/cedricmenec/brownfield-spec-atlas/actions/runs/49142739088). The [threat assessment](threat-assessment.md) describes the transport hardening, tested defenses and residual risks. P0 21/22. Next is BSA-022.
- BSA-022 completed on `80f4646`. The built wheel includes the packaged artifact schema. Installation into a fresh environment, CLI help and 47 unit/integration tests against that wheel passed. OpenSpec strict checked 21 product changes. Added the [release manifest](release-candidate.md), updated FR01–12 and NFR coverage, and created a local `v0.1.0-rc.1` tag without publishing. P0 22/22. Next is BSA-101.

- BSA-101 completed on `6b84444`. Ruff, 48 unittest tests and 22 strict OpenSpec changes passed. The CLI test changed a synthetic symbol and confirmed invalidation through evidence, claims and requirements with the previous run and a human decision byte-identical. Next is BSA-102.

- BSA-102 completed on `d2fd14b`. Ruff passed; 49 tests with pinned OpenSpec 2.4.0; 23 strict OpenSpec changes. Follow-up input-shape guard passed 12 offline snapshot tests. Next is BSA-104.

### BSA-103

- Blocked. ADR-007 and the task require explicit authorization for dynamic execution of a synthetic analyzed fixture in an isolated sandbox. No fixture execution was attempted. The default CLI remains static. BSA-104 is independent.

- BSA-104 completed on `0ef3564`. 50 tests and 24 strict OpenSpec changes passed with OpenSpec 2.4.0; Ruff passed. Pinned nested mixed-language snapshot with exclusions and verified anchors. Next is BSA-105.

- BSA-105 completed on `aa0c98b`. ADR-008 documents no-build with a clean-install offline replay, three recorded real benchmark campaigns, normalized fake-host exchange and quota tests in the 50-test suite; 25 strict OpenSpec changes passed. Next is BSA-106.

- BSA-106 completed on `51b3ba3`. Ruff passed; 50 tests with real candidate validation and CLI conflict, removal and addition checks; 26 strict OpenSpec changes passed. Neither worktree nor candidate changed. Next is BSA-107.

- BSA-107 completed on `0966ac3`. Three real static trials each on 42 and 420 files with strict OpenSpec, normalized times, 8 and 80 exportable prepared requirements, 0 USD external API per requirement. Discovery and analyst costs unmeasured. Keep CLI at observed scale; 27 strict product changes passed. Next is BSA-201.

- BSA-201 completed on `5395edb`. ADR-009 uses 420-file, 80-requirement measurements to defer additional infrastructure. Artifact writes took 0.03 s out of a 3.93 s local median. 28 strict product OpenSpec changes validated. Next is BSA-103 upon explicit isolated dynamic execution authorization.
