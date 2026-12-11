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
