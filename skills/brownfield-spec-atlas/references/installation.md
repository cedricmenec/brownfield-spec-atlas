# Installation and replay

From the BSA source checkout on Linux or macOS with Git, Python 3.12+ and Node.js 24:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
bsa --help
```

Install OpenSpec 2.4.0 by your package manager and pass its binary with `bsa export --openspec`. Alternatively, let npm place the pinned executable on the command path for the demo:

```sh
OPENSPEC_TELEMETRY=0 npx --yes --package=@fission-ai/openspec@2.4.0 \
  -c 'python scripts/demo.py --out runs/demo --openspec "$(command -v openspec)"'
```

Create the `runs` directory first and choose a new destination for each replay. The demo uses a disposable synthetic Git snapshot and prepared host observations. Candidate artifacts are under `runs/demo/run/candidate`. The replay performs no model calls.

Install the entire `skills/brownfield-spec-atlas` directory in an Agent Skills-compatible host, or read its `SKILL.md` and referenced files directly. The skill needs the installed BSA CLI available in the agent process. Confirm approval and data boundaries before reading a real repository.
