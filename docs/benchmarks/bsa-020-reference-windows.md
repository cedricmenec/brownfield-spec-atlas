# BSA-020 · Première campagne indépendante sous Windows

Résultats communiqués par l’utilisateur le 12 décembre 2026 pour PowerShell, Python 3.14 et `gpt-4o-mini-2024-07-18` aux deux rôles. Le dossier `runs/bsa-020-blind-20261212-103600` est resté local. Le Cloud n’a pas relu ses artefacts détaillés.

| Fixture | Correspondances | Prédictions | Golden | Précision | Rappel |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 12 | 12 | 12 | 100 % | 100 % |
| B | 6 | 11 | 12 | 54,55 % | 50 % |
| Holdout | 8 | 8 | 8 | 100 % | 100 % |
| Total | 26 | 31 | 32 | 83,87 % | 81,25 % |

Les effectifs par fixture sont reconstitués à partir des agrégats fournis et de deux répétitions sur un corpus de 6, 6 et 4 scénarios. Le code de sortie est `3`. La précision reste sous le seuil de 90 % et le rappel dépasse le seuil de 80 %. OpenSpec valide 6/6 essais. La couverture des statuts et l’intégrité des sources sont de 100 %. Les 13 requêtes coûtent 0,004938 USD selon l’estimation du lanceur. La latence et les coûts par rôle sont consultables dans le ledger local. BSA-020 reste ouverte.

## Fixture B

- **Extraction.** Cinq prédictions de B ne comptent pas au numérateur et six scénarios golden ne sont pas retrouvés. Cela ne permet pas de déduire six omissions d’extraction. Le refus d’annulation d’une commande dont l’état diffère de `placed` existe dans le code aux lignes 13–14 de `orders.py`. Il se situe hors des scénarios positifs du golden. Une prédiction qui le décrit correctement reste dans le dénominateur de précision étiquetée.
- **Évaluateur.** La décision initiale de B/1, prédiction 2, portait `match` et un identifiant nul alors que sa justification décrivait un cas hors golden. C’est une erreur de protocole avérée. La reprise a permis de terminer, mais la réparation exacte et son effet sur les scores doivent être lus dans les fichiers du run. Le test obsolète attend également un 204 pour une annulation répétée alors que le code renvoie 409. Promouvoir le résultat du test serait une erreur sémantique. Le cas négatif correspondant reste inchangé.
- **Preuves.** Le contrôle exige un statut identique, le même fichier et une plage qui chevauche celle du golden, en plus de la décision indépendante de revue. Les deux branches 204 de B correspondent à des comportements distincts. Un chevauchement compatible aide à cibler une revue, sans établir l’équivalence. Un statut identique ancré ailleurs peut signaler une mauvaise plage ou une autre branche réelle.

L’analyse hors ligne ci-dessous isole les erreurs de protocole et liste, pour chaque golden B manquant, les prédictions à preuve compatible ou à même chemin et statut. Elle fournit aussi les décisions finales et les prédictions non comptées. Valider manuellement les cas ambigus avant d’attribuer les pertes à l’extraction ou à la revue.

## Campagne comparative

Conserver le modèle évaluateur `gpt-4o-mini-2024-07-18`, les prompts métier, les options d’inférence, les deux répétitions isolées, le corpus et les seuils. Utiliser un dossier neuf avec l’extracteur `gpt-4.1-mini-2025-04-14` pour tester un modèle de génération ultérieure adapté à l’extraction structurée. Son gain sur BSA reste une hypothèse. N’utiliser aucun résultat du holdout pour régler les prompts.

Le snapshot apparaît dans le [SDK officiel OpenAI](https://github.com/openai/openai-python/blob/main/src/openai/types/shared/chat_model.py). Le [catalogue public models.dev](https://github.com/anomalyco/models.dev/blob/dev/providers/openai/models/gpt-4.1-mini.toml) indique la compatibilité Chat Completions, les sorties structurées, un contexte de 1 047 576 jetons, un tarif standard de 0,40 USD par million de jetons d’entrée et 1,60 USD par million en sortie. Il signale aussi une fin de disponibilité annoncée pour le 14 janvier 2027. Le Cloud n’a pas pu ouvrir les pages officielles de [tarifs](https://developers.openai.com/api/docs/pricing) et de [dépréciations](https://developers.openai.com/api/docs/deprecations), ni vérifier l’accès du projet de l’utilisateur. Confirmer ces données avant la campagne et effectuer la requête GET ci-dessous pour vérifier l’accès aux snapshots sans lancer d’inférence. Si le modèle est indisponible, arrêter cette campagne et définir un autre candidat explicitement.

La réservation maximale est de 2,813400 USD, calculée sur le contexte entier de chaque modèle et 4 096 jetons de sortie par appel. Elle inclut six extractions et jusqu’à douze appels au modèle évaluateur, dont au plus six corrections. Le plafond de lancement ci-dessous est de 3 USD. Le ledger applique le tarif du rôle concerné avant l’envoi et estime ensuite la dépense à partir des jetons observés, au tarif standard sans remise de cache. Les deux modèles de référence réservent au total 0,389844 USD avec les mêmes plafonds.

## Commandes PowerShell

Depuis le dépôt existant et son environnement virtuel. Le premier bloc n’effectue aucune inférence.

```powershell
$ErrorActionPreference = 'Stop'
git switch bsa/implementation
if ($LASTEXITCODE -ne 0) { throw 'Branche indisponible' }
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Mise à jour impossible' }
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python -m pip install .
if ($LASTEXITCODE -ne 0) { throw 'Installation de BSA impossible' }
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
$reference = (Resolve-Path 'runs\bsa-020-blind-20261212-103600').Path
$extractor = 'gpt-4.1-mini-2025-04-14'
$evaluator = 'gpt-4o-mini-2024-07-18'

& $python -m scripts.compare_evaluations --baseline $reference
if ($LASTEXITCODE -ne 0) { throw 'Analyse de la référence impossible' }
& $python -m scripts.evaluate_blind --plan --extractor-model $extractor --evaluator-model $evaluator --max-cost-usd 3
if ($LASTEXITCODE -ne 0) { throw 'Budget insuffisant' }
```

Le bloc suivant vérifie l’accès au projet, puis lance la campagne payante. Consultez la [procédure Windows](bsa-020-windows.md) si l’environnement virtuel et OpenSpec ne sont pas encore installés.

```powershell
$out = Join-Path (Resolve-Path runs).Path ("bsa-020-gpt41mini-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$secret = Read-Host 'Clé API OpenAI' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    foreach ($model in @($extractor, $evaluator)) {
        $metadata = Invoke-RestMethod -Method Get -Uri "https://api.openai.com/v1/models/$model" -Headers @{ Authorization = "Bearer $env:OPENAI_API_KEY" }
        if ($metadata.id -ne $model) { throw "Snapshot inattendu pour $model" }
    }
    & $python -m scripts.evaluate_blind --out $out --openspec $openspec --extractor-model $extractor --evaluator-model $evaluator --max-cost-usd 3
    $result = $LASTEXITCODE
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $secret.Dispose()
}
Write-Host "Code $result, dossier $out"
if ($result -in @(0, 3)) {
    & $python -m scripts.compare_evaluations --baseline $reference --candidate $out
}
```

Pour reprendre cette nouvelle campagne, ajoutez `--resume` avec le même dossier, les mêmes deux modèles et le même budget. Le comparateur contrôle les empreintes des sources, du golden et des prompts et vérifie que l’évaluateur est identique. Il fournit les scores par répétition, l’accord de Jaccard des identifiants golden retrouvés, les coûts par rôle et la durée cumulée des requêtes. Les durées locales de l’invocation sont exposées pour les nouveaux rapports. Le temps total du run de référence réparti sur plusieurs invocations reste inconnu. Deux répétitions permettent de constater une variation, sans établir une amélioration généralisable.
