# BSA-003 · Reuse spike

Corpus source revision `f3eba67`. Only synthetic A and B participated; holdout stayed out of tuning. Upstreams were read and executed outside the BSA checkout. Both declare MIT. No upstream source or package was incorporated.

| Variant | Version | Result |
| --- | --- | --- |
| A · Spec-gen | 1.2.6, `a3156fc1125511d440e3f3cfd1a1868b744267ce` | Static run completed on both. Spec generation and verification need a configured provider. No paid calls authorized. |
| B · DiUS code-only + OpenSpec | `ce859b342b9451a42d3a25e4628d0be039441d24` | Documentation and write contract reviewed. Direct execution under the BSA snapshot contract was skipped. Default writes within source and optional root-file changes conflict with the contract. A compatible adapter would still need provenance and export. |
| C · Composition | Same versions | Unrun. A comparable end-to-end result first needs compliant A/B execution and observable model usage. |

## Commands

- `gh repo view Caspersonn/spec-gen --json licenseInfo,defaultBranchRef,pushedAt` and equivalent DiUS check reported MIT. Both root LICENSE files also reported MIT.
- `npm view spec-gen-cli@1.2.6 dist.integrity gitHead --json` returned E404, unpublished on 2026-06-18. `gh release list --repo Caspersonn/spec-gen` showed no binary release.
- Cloned the verified Spec-gen revision under a temporary directory, ran `npm ci --ignore-scripts --no-audit --no-fund` (433 packages) and `npm run build` (exit 0).
- Extracted each fixture using `git archive f3eba67 tests/fixtures/<fixture> | tar -x --strip-components=3 -C <copy>` and committed each copy locally. A SHA `ec9766c9ba19a9d75f9fa049057b7bdae39ea7f1`, B SHA `5478c610734cd21aff1f4c44375aff741edf2704`.
- Ran `node <build>/dist/cli/index.js analyze --no-embed --force --max-files 20 --exclude '**/*.env'`. First trial returned exit 1, reporting missing configuration. Ran `CI=1 node <build>/dist/cli/index.js init </dev/null` in the disposable copies, then the same analysis command.
- Retrieved DiUS `skills/codebase-discovery/SKILL.md`, `README.md` and `references/write-contract.md` at the pinned revision over HTTPS. Reviewed code-only mode, expected outputs and write constraints.

## Observations

| Static trial | Init exit | Analyze exit | Files analyzed | Internal time | Wall time |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · invitations | 0 | 0 | 1 | 68 ms | 0.396 s |
| B · orders | 0 | 0 | 2 | 70 ms | 0.388 s |

Raw diagnostic excerpts were `Files analyzed: 1`, `Total time: 68ms`, `Files analyzed: 2` and `Total time: 70ms`. Each copy gained `ARCHITECTURE.md`, `.spec-gen/config.json` and analysis artifacts including `repo-structure.json`, `dependency-graph.json`, `llm-context.json` and `SUMMARY.md`. Git reported no changes to the committed fixture files. The canary value was absent from all five JSON reports on A. This is a bounded observation about this run, not a general confidentiality guarantee.

Static analysis executed zero model calls. Machine and host costs were unmeasured. No requirements were emitted or scored, so precision, recall and evidence resolution for generated requirements are unavailable. Symbol stability across revisions was untested. No quality, isolation or cost parity is claimed. The [ADR](../decisions/ADR-004-reuse.md) chooses the documented Git/text fallback and describes when to revisit it.
