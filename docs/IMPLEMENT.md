# Autonomous implementation runbook

## Objective
Implement the **entire 30-item backlog** in backlog.yaml: BSA-001 through BSA-022 (P0), BSA-101 through BSA-107 (P1), BSA-201 (P2). P0 must pass its Definition of Done before extensions proceed. Conditional tasks are evidence-driven, not permission to build needless infrastructure. The product dossier contains the full acceptance criteria. This file supersedes its original P0-only launch prompt.

## Step 0
Read AGENTS.md, docs/product-dossier.md, backlog.yaml and docs/progress.md. Inspect current branch and repository. Bootstrap files exist but all tasks remain todo; do not mark BSA-001 done until CI/lint/test and OpenSpec product initialization are actually checked. Preserve any user changes. Use a dedicated implementation branch or the Codex-provided branch.

## Loop
1. Select the lowest-priority-number eligible task with all dependencies done; enforce P0 gate.
2. Read its acceptance and relevant requirements. Use OpenSpec product changes for new implementation; pin the tool version after checking upstream documentation. Keep analyzed-candidate specs separate from BSA's own specs.
3. For BSA-003, investigate Spec-gen and DiUS, license, safe execution and adapter/fallback. If the cloud environment has no network or external model credentials, document the evidence available, run safe local checks, and use the smallest compliant fallback. Do not pretend to have executed a benchmark.
4. Implement minimal tested increment. Run unit/integration and applicable security/schema/OpenSpec checks. If failing, correct at most once more; block with evidence if still failing.
5. Update backlog status, actual commands and results, evidence, and progress log. Commit atomically. If the host cannot commit, record diff and let host handle commit; do not invent SHA. A task may be done only if acceptance is satisfied.
6. Continue without asking routine questions. For irreducible authorization, budget or security blockers, record them and continue independent eligible tasks. Never perform paid calls or dynamic analysis beyond granted permission.
7. At M4, compare golden/holdout metrics, record actual costs and thresholds. If P0 gate fails, don't announce MVP accepted or start gated P1/P2. If passed, continue P1 and P2 in dependency order. For BSA-201, a measured ADR concluding no infrastructure needed can satisfy acceptance; do not automatically add MCP, DB, or web UI.

## Session and budget
Use the existing Codex Cloud environment and its limits. External paid API budget defaults to zero without explicit user authorization. Use Codex reasoning and fake adapters/local deterministic tests where sufficient; a real eval blocked by host constraints remains blocked or partial. No unlimited loops. When context or resources run low, commit a checkpoint and update docs/progress.md. Next session reads the repo, not chat history. Stop only when all eligible tasks are validated or remaining work is blocked/conditional, or the host budget/session ends.

## Definition of Done
- P0: all 22 tasks meet documented acceptance, actual CI/test evidence, no source writes or secret leakage, two fixtures + holdout evaluated, OpenSpec output validated, quality/cost thresholds measured, limitations documented.
- Full backlog: P0 gate passed, P1/P2 tasks validated or explicitly blocked with reason and conditions; no silent omission or false completion. Conditional no-build decisions need evidence.
- Deliver branch/PR, task status counts by priority, actual test commands/results, benchmark metrics/costs, ADRs, documentation, outstanding blockers, next eligible task. Do not merge or publish releases automatically.

## Codex resume prompt
Read AGENTS.md, docs/IMPLEMENT.md, backlog.yaml, docs/progress.md and relevant sections of docs/product-dossier.md. Resume the entire backlog from the next eligible task. Verify previous evidence; do not repeat already validated tasks. Continue within session/budget limits and checkpoint. Produce or update a PR for review.
