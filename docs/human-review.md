# Human review

Use the questions in the audit report to conduct an interview with the designated product owner, domain owner or maintainer. Record the person's answer and decision after the interview. The operator is responsible for authenticating the person and confirming that they may decide for the scope.

Save a UTF-8 JSON object with `author`, `role`, `question`, `answer`, `decision`, `requirement_id`, and `evidence_ids`. Role values are `product-owner`, `domain-owner` and `maintainer`. Decisions are `accepted`, `rejected` and `deferred`. Evidence IDs refer to the extraction at its original Git commit. Preserve the original rationale when appending a later decision.

```sh
bsa decide --run <previous-run> --file <local-response.json>
bsa decisions --run <previous-run>
```

The journal records the date in UTC and each entry links to its predecessor. Local filesystem permissions protect the journal. The hashes reveal inconsistent content, while identity and authority come from the interview process. The journal does not rewrite observations or automatically approve an OpenSpec candidate.
