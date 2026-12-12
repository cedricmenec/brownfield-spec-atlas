# BSA-020 on Windows with PowerShell

Use a normal PowerShell session with Git for Windows, Node.js 24 and Python 3.12, 3.13 or 3.14. Choose a local NTFS checkout with permission to create files and hard links. Avoid redirected folders, junctions and shared network drives for the workspace and run. The virtual environment can be used without activation or an execution-policy change. Run the following in a directory where you want the new checkout.

## Install and verify without model calls

```powershell
$ErrorActionPreference = 'Stop'
git clone --branch bsa/implementation https://github.com/cedricmenec/brownfield-spec-atlas.git
if ($LASTEXITCODE -ne 0) { throw 'Git clone failed' }
Set-Location brownfield-spec-atlas

py -3.14 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment' }
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python -m pip install .
if ($LASTEXITCODE -ne 0) { throw 'Python installation failed' }
npm.cmd install --prefix .venv --no-audit --no-fund @fission-ai/openspec@2.4.0
if ($LASTEXITCODE -ne 0) { throw 'OpenSpec installation failed' }
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
$env:OPENSPEC_TELEMETRY = '0'
& $openspec --version
if ($LASTEXITCODE -ne 0) { throw 'OpenSpec version check failed' }
& $python -m scripts.evaluate_blind --help
if ($LASTEXITCODE -ne 0) { throw 'BSA-020 launcher check failed' }
```

Substitute `py -3.12` or `py -3.13` if needed. The OpenSpec command above should report `2.4.0`. Use `npm.cmd` and pass the full `openspec.cmd` path to BSA. BSA resolves the standard npm shim and invokes its JavaScript entry with Node.

## Run the evaluation

Confirm the API model, standard-tier pricing and budget envelope in the [evaluation protocol](bsa-020-evaluation.md#commands). The following block sends requests to OpenAI using the key you enter. Use a project key dedicated to the approved evaluation. Enter the key at the hidden prompt. It is scoped to the current shell while the evaluator runs.

```powershell
New-Item -ItemType Directory -Force -Path runs | Out-Null
$out = Join-Path (Resolve-Path runs).Path ("bsa-020-blind-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$secret = Read-Host 'OpenAI API key' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    & $python -m scripts.evaluate_blind --out $out --openspec $openspec
    $result = $LASTEXITCODE
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $secret.Dispose()
}
Write-Host "Exit code $result"
Write-Host "Results in $out"
```

Exit `0` means the measurement gate passed. Exit `3` means completed scores did not reach the gate, and exit `2` means the evaluation could not finish. Inspect `report.json` for scores and `usage.json` for the request ledger, observed token counts and estimated cost. If the run stopped early, review the ledger before starting another run. Keep predictions and reviews separate from the golden fixtures.
