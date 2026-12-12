## Decision

Keep the POSIX file lock and use a native Windows byte-range lock. Retain the lock file and hold the kernel-managed lock for the entire budget read, check and write. Reject unsafe file types and redirected or multiply linked lock files. On Windows resolve the npm `openspec.cmd` to its corresponding Node entry point and launch the validator without shell command parsing. Keep existing BSA-020 scoring and cost policy.
