## Decision

Bind each extraction task to the validated inventory hash. Write completed results with an atomic first-writer-wins link. An interrupted submission leaves the task pending. Verify existing results before skipping them on resume. This contract covers process interruption, with power-loss durability outside the scope of the test.
