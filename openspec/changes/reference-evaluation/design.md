## Decision

Use prepared observations for a provider-free replay and clearly separate its exact contract scores from the lexical proxy and from independent model quality. Independently authored golden data is loaded after extraction. Replays have zero model calls. Agent usage outside those replays is unknown.

For the independent evaluation, freeze all predictions before loading the golden labels. Send only screened source excerpts to stateless extraction requests without tools. Use a separate reviewer request for semantic matching and apply deterministic evidence checks before counting a match. Reserve the full per-request cost envelope and cap the number of requests. The budget ledger records observed tokens separately from the price estimate.
