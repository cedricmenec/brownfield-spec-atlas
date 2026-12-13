# Review candidates against existing OpenSpec specs

After auditing the run, compare the proposed specs with a local, authorized ref in the same repository.

```powershell
bsa diff-specs --run .\runs\discovery --base-ref main
```

The JSON includes both commit IDs and a unified line diff for each nonidentical `openspec/specs/<capability>/spec.md`. A `conflict` needs review of the proposed and existing text. `missing-from-candidate` identifies an existing spec omitted from the candidate. Keep it unless the PR expressly approves a removal. The command refuses an excluded baseline document and never applies edits.

Validate the candidate using `bsa export` and stage only the approved edits in a review branch. Attach the comparison to the PR alongside the evidence links. The candidate itself may have incomplete coverage.
