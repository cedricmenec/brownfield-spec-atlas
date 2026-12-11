## Decision

Recompute audit before rendering and verify evidence across all input artifacts. Build the candidate in a temporary directory, run the pinned upstream format validator, then rename it into the run directory. Refuse an existing candidate.
