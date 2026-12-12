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

On Windows, use PowerShell in a local NTFS checkout. Invoke the virtual environment directly and use npm's Windows shim:

```powershell
py -3.14 -m venv .venv
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python -m pip install .
npm.cmd install --prefix .venv @fission-ai/openspec@2.4.0
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
New-Item -ItemType Directory -Force -Path runs | Out-Null
& $python scripts/demo.py --out runs/demo --openspec $openspec
```

The Windows installation and offline replay also support Python 3.12 and 3.13.

Install the entire `skills/brownfield-spec-atlas` directory in an Agent Skills-compatible host, or read its `SKILL.md` and referenced files directly. The skill needs the installed BSA CLI available in the agent process. Confirm approval and data boundaries before reading a real repository.
