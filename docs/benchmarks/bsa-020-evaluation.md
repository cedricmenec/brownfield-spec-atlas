# BSA-020 · Reference corpus evaluation

## Measured replay

Run from the product checkout with editable or installed BSA and Node 24:

```sh
OPENSPEC_TELEMETRY=0 npx --yes --package=@fission-ai/openspec@2.4.0 \
  -c 'python scripts/evaluate.py --openspec "$(command -v openspec)" --repeats 3'
```

[Raw results](../../benchmarks/replay-results.json) cover three runs per fixture. Each run used a separate Git snapshot, constructed and audited prepared observations, published a candidate and invoked the pinned OpenSpec validator. The source bytes and Git metadata were identical before and after each run. These experiments used zero provider calls. Host time and money for inference were unavailable. (The recorded time is local pipeline execution including validation.)

| Fixture | Replayed matches / emitted / golden | Lexical status matches / hits | Status coverage | Median local time |
| --- | ---: | ---: | ---: | ---: |
| A · invitations | 6 / 6 / 6 | 6 / 6 | 2 / 2 tracked, 1 eligible | 382.0 ms |
| B · orders | 6 / 6 / 6 | 6 / 8 | 2 / 2 tracked, 2 eligible | 351.3 ms |
| Holdout · reservations | 4 / 4 / 4 | 4 / 4 | 1 / 1 tracked, 1 eligible | 337.9 ms |

The prepared inputs preserve all 16 expected scenarios and their evidence per repetition. Every replayed evidence reference resolved. Observations were assembled with prior knowledge of the corpus, including the holdout. The perfect replay score measures preservation of the supplied records. It provides no independent estimate of discovery quality. The lexical baseline matches HTTP return codes solely by source line and value, so its coverage is a proxy. It finds two extra status branches in B and does not infer a condition, resolve a contradiction or produce an OpenSpec candidate. Status coverage counts tracked entries with a ledger entry; none claims complete semantic coverage. Contradictions and screening canaries were exercised separately in the test suite.

## Independent host trial

Cloud provides `codex-cli 0.172.0-alpha.2`, which reported a ChatGPT login. A read-only, ephemeral run on one synthetic TypeScript fixture failed at app-server startup with `Read-only file system (os error 30)`. The automatic execution review denied the escalation because an authenticated external evaluation might incur API cost without explicit authorization. There was no completed prediction, token observation, model-cost measurement or independent review in that attempt. No external API credential or paid run was used.

BSA-020 remains blocked. To close it, run bounded host extraction over A, B and the holdout with the golden data inaccessible to the extractor, then run independent review and scoring. Record the model and execution context, valid evidence, actual precision and recall, coverage and observable usage. Keep unknown cost explicit and document any threshold miss. A fresh approved evaluator or explicit authorization and budget with a functioning runtime is required to attempt the blocked run. BSA-021, BSA-022 and the M5 extensions remain gated.

## Reproduction on a local computer

The Cloud diagnostic traced the startup error to the read-only `/home/agent/.codex/state_5.sqlite` path. `codex app-server </dev/null` started successfully through the approved command wrapper. This probe sent no model prompt. Both the standard command sandbox and the approved command wrapper received HTTP 403 from the Cloud CONNECT proxy for `api.openai.com`. This environment also has no `OPENAI_API_KEY` binding. The evaluation uses a fixed-model API request without tools instead of interactive Codex authentication, so its request and dollar envelope are bounded and the extractor receives only the screened source.

### Commands

Use a fresh output directory and a dedicated API project with authorization to use `gpt-4o-mini-2024-07-18`. Confirm the model's standard-tier rates and context on the [official model page](https://platform.openai.com/docs/models/gpt-4o-mini) before running. The ceiling assumes $0.15 per million input tokens and $0.60 per million output tokens or lower. Provision the key securely as `OPENAI_API_KEY` or read it silently as shown. The API key is kept out of artifacts. The following commands use Bash, Python 3.12+ and Node.js 24.

```bash
git clone --branch bsa/implementation https://github.com/cedricmenec/brownfield-spec-atlas.git
cd brownfield-spec-atlas
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
npm install --prefix .venv @fission-ai/openspec@2.4.0
read -rsp 'OpenAI API key: ' OPENAI_API_KEY
printf '\n'
export OPENAI_API_KEY
mkdir -p runs
python -m scripts.evaluate_blind --out runs/bsa-020-blind \
  --openspec "$PWD/.venv/node_modules/.bin/openspec" --extractor-model gpt-4o-mini-2024-07-18 --evaluator-model gpt-4o-mini-2024-07-18
result=$?
unset OPENAI_API_KEY
printf 'Evaluation exit code %s\n' "$result"
```

The runner makes at most 18 standard-tier requests: six extractions, six reviews and at most one targeted correction per review. Its pessimistic reservation at the documented rates is $0.389844, based on the full model context and the per-call output cap. Each call is reserved before transmission. A schema or consistency error can trigger one targeted reviewer correction per trial. Transport failures do not trigger automatic retries. The ledger reports observed response token counts and a standard-price estimate; reconcile that estimate with your project billing for final cost. A failed or interrupted run keeps its reservations and existing outputs. Examine `runs/bsa-020-blind/usage.json` before authorizing a new run.

All extraction requests are stateless and tool-free. They contain only screened Git source, line numbers and instructions. The runner freezes and hashes all six predictions before reading any golden file. Each reviewer request is separate and receives that fixture's source, frozen predictions and golden data for semantic adjudication. The deterministic scorer requires a valid reference, matching status and overlapping source range before counting a reviewed match. Unsupported outputs and outputs outside the gold stay in the published precision denominator; supported extras are also reported separately. Status coverage and lexical baseline proxies are reported per fixture. The measurement gate applies the product's 90% precision and 80% recall to pooled labeled scenarios and requires complete status coverage and successful OpenSpec publication checks for each trial. Review the per-fixture and holdout results and candidate safety separately before closing BSA-020.

Use the [PowerShell checkpoint procedure](bsa-020-windows.md#reprendre-un-run-interrompu) for an interrupted run. For a new campaign the default model is Luna for each role. To reproduce the reference explicitly pass `--extractor-model gpt-4o-mini-2024-07-18 --evaluator-model gpt-4o-mini-2024-07-18`. Exit 0 here means the historical golden measurement gate passed. Official BSA-020 acceptance now uses the independent offline finalization in ADR-005. Exit 3 means the run completed below the gate. Exit 2 means the run could not complete. The run output contains `report.json`, `usage.json`, frozen predictions and the independent review decisions. The local mock test exercises request separation and scoring only; it provides no measured model precision, recall or cost.

For a native Windows run, follow the [PowerShell procedure](bsa-020-windows.md).

La [campagne Windows de référence et le protocole de comparaison](bsa-020-reference-windows.md) documentent les résultats réels communiqués et les commandes de comparaison hors ligne.
