# Requirements extraction

Use the proposed capability map as a work queue. Read only eligible evidence at the pinned commit. Trace entry points, authorization, state transitions, and side effects. Include nominal, alternative, error and invariant scenarios where observed. Do not equate static tests with verified execution.

Submit a JSON array with `bsa extract --run <run> --file <observations.json>`. Each item must supply its `capability_id` from the domain map, `title`, `behavior` and `scenarios`. Each scenario has a `given` list, `when` text, a `then` list, a `type` (nominal, alternate, error, invariant), and an `anchor` with `path`, `start_line` and `end_line`. Include the observable outcome, including relevant persisted changes, in `then`.

The CLI resolves and hashes the anchors. The resulting observations are pending review. Keep unknown behavior and contradictions in an audit record. Never use an assertion from an obsolete comment as implementation evidence.
