## Decision

Use prepared observations for a provider-free replay and clearly separate its exact contract scores from the lexical proxy and from independent model quality. Independently authored golden data is loaded after extraction. Replays have zero model calls. Agent usage outside those replays is unknown.

For the independent evaluation, freeze all predictions before loading the golden labels. Send only screened source excerpts to stateless extraction requests without tools. Use a separate reviewer request for semantic matching and apply deterministic evidence checks before counting a match. Reserve the full per-request cost envelope and cap the number of requests. The budget ledger records observed tokens separately from the price estimate.

The review provider uses strict Structured Outputs on the pinned model. A local validation pass checks completeness, unique prediction indexes, uniqueness of positive golden assignments and evidence compatibility. A malformed review can receive one correction of the affected decisions, with already usable decisions fixed. The original response and per-row diagnostics remain available. No fallback decision can promote a prediction.

A single process holds the evaluation lock. Before each request the runner records a fixed reservation. It stores a checked response and receipt atomically before marking the reservation complete, so resume can recover an interrupted ledger update. A legacy run is reusable when the recorded request and response hashes and Git evidence match the reconstructed context. A reservation without a verified response remains charged against the ceiling.

Comparison campaigns pin extractor and evaluator independently. The reference uses the original snapshot at both stages. A versioned local campaign configuration records the selected rates and budget before spending and prevents resuming with different assumptions. A separate offline comparator checks that the evaluator, corpus and prompts agree before comparing quality, repeat agreement, costs and API latency.

A review-only comparison reads a completed extraction campaign and verifies its frozen predictions, receipts and scoring context. It records provenance separately from its own usage and never dispatches extraction. Offline comparison requires the exact same prediction hashes before attributing changes to the evaluator.

An offline check may reconstruct scored results, verify frozen artifacts and package unmatched predictions for independent human adjudication. Separately validated OpenSpec previews can include confirmed additional behavior. The historical evaluator, official gate and original publication artifacts stay unchanged pending approval of ADR-005.
