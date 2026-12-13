# BSA-020 · Réévaluer les six extractions Luna

La troisième campagne combine l’extracteur `gpt-6-luna` déjà exécuté et un nouvel évaluateur `gpt-6-luna`. Elle réutilise les six prédictions figées de `runs/bsa-020-gpt6luna-20261212-145147`. Le lanceur vérifie les reçus d’extraction, les empreintes des requêtes et réponses, les preuves et le contexte avant d’envoyer une revue. Une divergence interrompt la campagne. Les six extractions et leur contexte doivent être enregistrés. La revue de la deuxième campagne peut encore être en cours, mais la comparaison hors ligne exige trois rapports terminés. Le dossier source est lu sans écriture et ses résultats sont conservés.

Le nouveau dossier contient ses propres revues indépendantes, reçus, diagnostics, scores et artefacts OpenSpec. Chaque requête d’évaluation est indépendante et sans outil. Elle reçoit la source, les prédictions figées et le golden. Elle ne reçoit aucune décision de la deuxième campagne. Les prompts, le corpus, les ancrages et les règles de notation restent inchangés. Le client interdit les appels d’extraction dans ce mode. Les reçus importés figurent à part dans `extraction-provenance.json` et leurs coûts restent dans la deuxième campagne.

## Budget

Le plan réserve **2,249664 USD** au maximum sous le plafond de **2,50 USD** ci-dessous, pour six revues et au plus une correction chacune. Il utilise le tarif long contexte de Luna par prudence pour la réservation. Le [catalogue API](https://github.com/anomalyco/models.dev/blob/dev/providers/openai/models/gpt-6-luna.toml) indique 0,10 USD par million de jetons d’entrée et 0,50 USD en sortie au tarif standard, puis 0,20 USD et 0,75 USD au-delà de 272 000 jetons. Vérifiez le tarif de votre projet et le tarif officiel avant l’exécution. La page officielle de [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) était inaccessible depuis le Cloud. Les tarifs et l’accès en production restent à confirmer localement.

## PowerShell et Python 3.14

Depuis le dépôt existant et l’environnement virtuel créé avec Python 3.14. Consultez la [procédure d’installation Windows](bsa-020-windows.md) si nécessaire. Le premier bloc est hors ligne après la mise à jour des dépendances.

```powershell
$ErrorActionPreference = 'Stop'
git switch bsa/implementation
if ($LASTEXITCODE -ne 0) { throw 'Branche indisponible' }
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Mise à jour impossible' }
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python --version
& $python -m pip install .
if ($LASTEXITCODE -ne 0) { throw 'Installation de BSA impossible' }
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
$baseline = (Resolve-Path 'runs\bsa-020-blind-20261212-103600').Path
$source = (Resolve-Path 'runs\bsa-020-gpt6luna-20261212-145147').Path
$out = Join-Path (Resolve-Path runs).Path ("bsa-020-gpt6luna-review-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$reevalArgs = @('--out', $out, '--openspec', $openspec, '--reuse-extractions', $source, '--extractor-model', 'gpt-6-luna', '--evaluator-model', 'gpt-6-luna', '--max-cost-usd', '2.5')
& $python -m scripts.evaluate_blind --plan @reevalArgs
if ($LASTEXITCODE -ne 0) { throw 'Plan budgétaire invalide' }
```

Le bloc suivant vérifie l’accès au modèle puis envoie les nouvelles revues. Pour reprendre après interruption, remettez dans `$out` le chemin du dossier de la troisième campagne, recréez `$reevalArgs` avec ce chemin et ajoutez `--resume` à l’invocation. Gardez le même dossier source et le même budget.

```powershell
$secret = Read-Host 'Clé API OpenAI' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    $model = Invoke-RestMethod -Method Get -Uri 'https://api.openai.com/v1/models/gpt-6-luna' -Headers @{ Authorization = "Bearer $env:OPENAI_API_KEY" }
    if ($model.id -ne 'gpt-6-luna') { throw 'Identifiant de modèle inattendu' }
    & $python -m scripts.evaluate_blind @reevalArgs
    $result = $LASTEXITCODE
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $secret.Dispose()
}
Write-Host "Code $result, dossier $out"
```

## Comparer les trois campagnes hors ligne

Après un code de sortie `0` ou `3`, ou depuis une session ultérieure après avoir défini les trois chemins, lancez la comparaison. Un code `2` signale un blocage de protocole ou d’intégrité.

```powershell
& $python -m scripts.compare_evaluations --baseline $baseline --candidate $source --reevaluation $out
```

La comparaison référence → deuxième campagne isole le changement d’extracteur. La comparaison deuxième → troisième exige les mêmes six empreintes de prédiction et zéro appel d’extraction dans le nouveau ledger. Elle compare les coûts et latences de revue seulement. Pour B, elle fournit les décisions qui changent par prédiction, les erreurs de protocole et les preuves incompatibles. Un changement de verdict est une piste de revue et ne suffit pas à attribuer une erreur au modèle.

Les rapports distinguent la précision golden, le rappel golden et la précision incluant les comportements supplémentaires que l’évaluateur soutient avec une preuve résolue. Les trois mesures conservent leurs dénominateurs existants. La précision incluant les comportements supplémentaires n’entre pas dans le gate BSA-020.

Les résultats des campagnes 2 et 3 sont à lire à partir des dossiers locaux. Aucun score n’a été extrapolé à partir du premier benchmark.

Le [bilan des trois campagnes](bsa-020-three-campaigns.md) décrit la comparaison explicite des évaluateurs et l’adjudication hors ligne.
