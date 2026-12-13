## Decision

Resolve refs through read-only Git plumbing without replacement refs or lazy fetch. Use an ordinary repository root with local Git storage. Refuse paths with symlinks or traversal, and reuse existing run directories only when their configuration matches. Configuration and manifest are written together.
