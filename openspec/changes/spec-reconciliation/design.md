## Approach

Read the existing specs as screened Git blobs, regenerate the candidate from its verified audit, and emit unified diffs. The command keeps original and candidate content untouched. It refuses to summarize a baseline whose matching specs are outside the approved scope.
