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
    & $python -m scripts.evaluate_blind --out $out --openspec $openspec --extractor-model gpt-4o-mini-2024-07-18 --evaluator-model gpt-4o-mini-2024-07-18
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

## Reprendre un run interrompu

Depuis le dépôt existant, dans PowerShell, mettez à jour la branche et réinstallez BSA dans le même environnement virtuel. Utilisez le répertoire du run existant, avec son `usage.json` et ses fichiers de prédictions et de revue. Gardez une copie locale de ce dossier avant la reprise. La reprise restaure les modèles du dossier. Les anciens dossiers sans configuration enregistrée utilisent `gpt-4o-mini-2024-07-18` aux deux rôles.

```powershell
$ErrorActionPreference = 'Stop'
git switch bsa/implementation
if ($LASTEXITCODE -ne 0) { throw 'Impossible de sélectionner la branche' }
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Mise à jour impossible' }
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python -m pip install .
if ($LASTEXITCODE -ne 0) { throw 'Réinstallation de BSA impossible' }
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
$out = (Resolve-Path 'runs\bsa-020-blind-20261212-103600').Path

$secret = Read-Host 'Clé API OpenAI' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    & $python -m scripts.evaluate_blind --resume --out $out --openspec $openspec
    $result = $LASTEXITCODE
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $secret.Dispose()
}
Write-Host "Code de sortie $result"
```

Le lanceur vérifie les empreintes des requêtes et réponses, les preuves Git et le contexte d’évaluation. Les réponses déjà enregistrées sont réutilisées. Avec six extractions et deux revues en cache, la reprise appelle uniquement le correcteur de la revue B et les revues manquantes. Chaque revue invalide a droit à une seule correction ciblée. Le plafond de campagne est de 18 requêtes, réservations historiques comprises, soit 0,389844 USD aux [tarifs documentés](bsa-020-evaluation.md#commands). Une réservation interrompue sans réponse vérifiable bloque la reprise de cet appel afin d’éviter une facturation en double.

La revue d’origine reste disponible dans `1-b-review.json`. Consultez `1-b-review-diagnostics.json` pour identifier la prédiction et la violation, puis `1-b-review-repair.json` pour voir la décision indépendante de correction. La copie finale de notation n’attribue jamais un identifiant sans décision de revue valide et preuve compatible. Toutes les prédictions d’origine restent dans le dénominateur.

Un code `2` signale un problème technique ou de protocole. Un code `3` signale un résultat mesuré sous le seuil. Si l’essai aboutit, `report.json` donne le rappel par fixture et répétition, dont celui de B en répétition 1, ainsi que les scores agrégés. Le code de sortie conserve les critères agrégés existants.
