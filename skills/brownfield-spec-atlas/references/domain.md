# Capability mapping

Review eligible source declarations and follow responsibilities across entry points, state and side effects. Propose capabilities by responsibility and identify actors, business terms and dependencies. Treat the boundaries as hypotheses. Do not treat package names as confirmation of a bounded context.

Provide a JSON list to `bsa domain --run <run> --file <proposals.json>`. Each object has `name`, `actors` (nonempty text list), `responsibility`, `glossary` (term-to-definition object), `dependencies` (names of other proposals, or an empty list) and `anchor` with `path`, `start_line` and `end_line` at the pinned commit. The resulting `domain-map.json` contains evidence IDs and marks every boundary as a hypothesis.
