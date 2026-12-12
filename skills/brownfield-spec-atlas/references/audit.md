# Evidence audit

Review extraction from the source snapshot without assuming its observations are accurate. Inspect related entry points, authorization and error branches, comments and static tests. Seek missing cases and counterexamples independently of the extractor's selected anchors.

Submit a JSON array to `bsa audit --run <run> --file <decisions.json>`. Each object has a `requirement_id`, `outcome` (supported, question, contradicted), a bounded `reason` and a list of `counterexamples`. For a contradiction, provide at least one path and line range that resolves at the pinned commit. Supply an empty list for supported or unresolved decisions.

The auditor preserves the conflicting material and open questions. Missing reviews and comment-only support stay out of eligible export. Static audit records an observation and does not approve business intent.
