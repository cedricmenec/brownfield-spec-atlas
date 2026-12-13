# Static language and package coverage

Run `bsa recon --run <run>` or `bsa architecture --run <run>`. Both read eligible files from the pinned Git revision.

| Source | Covered declarations | Limits |
| --- | --- | --- |
| Python | Python AST top-level functions including async functions | No classes, nested functions or runtime resolution. Syntax unsupported by the running interpreter marks the file partial. |
| TypeScript | Named, unindented, single-line `export function` and `export async function` starts in `.ts` | Text hints can miss formatting variants and ambient declarations. |
| JavaScript | Same hints for ES modules in `.js` and `.mjs` | No CommonJS, default/arrow exports, JSX or TypeScript transpilation. |
| Other | Paths and inventory classification | No language declarations. |

The nearest directory with screened manifests defines the package hint. Each component lists all eligible manifests in that directory, or an empty list. This works independently of whether a root manifest exists. Membership is a filesystem heuristic. Workspace configuration, dependency resolution, deployment boundaries and build execution stay outside the inspection.

The synthetic contract in `tests/test_inventory.py` covers nested packages, screened manifests, unknown language, and declaration evidence linked to the pinned JavaScript blob. The historical benchmark fixtures are unchanged.
