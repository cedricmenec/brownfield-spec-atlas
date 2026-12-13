# BSA-020 · Bilan de trois campagnes

Le tableau conserve les chiffres historiques communiqués par l’utilisateur. Le Cloud a vérifié l’archive de la troisième campagne et reproduit la validation finale ci-dessous. Les scores détaillés et les verdicts de la deuxième campagne restent dans le dossier Windows de cette campagne.

| Campagne | Extracteur | Évaluateur | Précision golden | Rappel golden | Avec extras soutenus | Coût estimé |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 · Référence historique | GPT‑4o mini épinglé | GPT‑4o mini épinglé | 83,87 % | 81,25 % | À relire localement | 0,004938 USD |
| 2 · Extraction Luna | GPT‑6 Luna | GPT‑4o mini épinglé | À relire localement | À relire localement | À relire localement | À relire localement |
| 3 · Réévaluation Luna | GPT‑6 Luna, six extractions réutilisées | GPT‑6 Luna | 88,89 % | 100 % | 91,67 % | 0,002253 USD pour la revue |

La première campagne a validé 26 correspondances sur 31 prédictions et 32 scénarios attendus. La deuxième a produit les 36 prédictions réutilisées par la troisième. La troisième valide 32 correspondances, avec un ajout soutenu par le modèle, trois prédictions non comptées, zéro erreur de correspondance des preuves, OpenSpec 6/6 et intégrité des sources 100 %. Elle n’a émis aucun appel d’extraction. Le code de sortie reste `3` pour les campagnes 1 et 3 sous les critères en vigueur lors de ces exécutions.

La comparaison 2 → 3 isole l’évaluateur à prédictions fixes. La troisième retrouve tous les scénarios. Le détail des décisions de B doit être relu pour quantifier les erreurs de l’évaluateur précédent et identifier celles qui relèvent d’un désaccord sémantique, d’une erreur de protocole ou d’une preuve insuffisante. L’[ADR méthodologique](../decisions/ADR-005-semantic-precision.md) a été approuvée le 13 décembre 2026. La validation finale sur le run réel a abouti après la revue indépendante décrite ci-dessous.

## Validation hors ligne sous PowerShell

Utiliser le dépôt à jour, son environnement virtuel et OpenSpec 2.4.0. Les commandes n’utilisent aucune clé API.

```powershell
git switch bsa/implementation
git pull --ff-only
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python -m pip install .
$openspec = (Resolve-Path '.venv\node_modules\.bin\openspec.cmd').Path
$first = (Resolve-Path 'runs\bsa-020-blind-20261212-103600').Path
$second = (Resolve-Path 'runs\bsa-020-gpt6luna-20261212-145147').Path
$third = (Resolve-Path 'runs\bsa-020-gpt6luna-dual-20261213-164307').Path
& $python -m scripts.compare_evaluations --baseline $first --candidate $second --reevaluation $third
& $python -m scripts.compare_evaluations --baseline $second --candidate $third --vary evaluator
& $python -m scripts.adjudicate_evaluation --run $third --out 'runs\bsa-020-adjudication-input'
```

Le comparateur exige les mêmes sources, prompts, corpus et répétitions. La comparaison d’extracteurs impose un évaluateur identique. Le mode évaluateur exige un extracteur identique, la provenance de la deuxième campagne, les six mêmes empreintes de prédiction et aucun appel d’extraction dans la troisième. Les différences de décision de B figurent sous `fixture_b_evaluator_changes`.

Le dernier appel vérifie les reçus, recalculs et preuves figées et écrit un paquet de revue local sans les verdicts historiques. L’envoyer à un relecteur indépendant du générateur et des deux évaluateurs. Examiner les trois prédictions signalées de B ainsi que l’ajout soutenu par l’évaluateur. Les cibles sont extraites du rapport pour chaque essai. Si le nombre ou la fixture diffère des chiffres communiqués, consigner l’écart. Pour chaque cible, le relecteur vérifie les préconditions, l’effet observable, la preuve et les doublons avec toutes les prédictions de l’essai et les scénarios golden. Il justifie chaque réponse et attribue le même identifiant conceptuel aux formulations du même comportement.

Créer un fichier `runs\bsa-020-adjudication-decisions.json` séparé. Utiliser l’empreinte `packet_sha256` écrite dans `offline-report.json`. Le format est illustré ci-dessous avec un indice fictif.

```json
{
  "packet_sha256": "<empreinte de offline-report.json>",
  "reviewer": "<identifiant du relecteur indépendant>",
  "decisions": [
    {
      "trial": "1-b",
      "prediction": 99,
      "verdict": "unresolved",
      "reason": "La condition et les effets ne sont pas établis.",
      "checks": {"condition": false, "effect": false, "evidence": false, "distinct": false},
      "behavior_id": null
    }
  ]
}
```

Fournir exactement une décision pour chaque indice de `target_indices`. Les verdicts admis sont `supported-extra`, `duplicate`, `unsupported` et `unresolved`. Pour soutenir un ajout, renseigner les quatre contrôles à `true`, documenter la justification et donner un identifiant unique dans l’essai. Le script recalcule les preuves, exige le statut dans l’extrait pour ce corpus et rejette les doublons textuels ou d’identifiant. Les doublons sémantiques entre formulations différentes restent sous la responsabilité du relecteur.

```powershell
& $python -m scripts.adjudicate_evaluation --run $third --out 'runs\bsa-020-adjudication-verified' --decisions 'runs\bsa-020-adjudication-decisions.json' --openspec $openspec
```

Les candidats courants restent limités aux correspondances golden. Cette dernière commande peut produire des prévisualisations OpenSpec séparées avec les ajouts confirmés. Elles traversent les contrôles existants d’audit et de validation OpenSpec. `offline-report.json` conserve les résultats historiques et indique séparément la précision sémantique adjudiquée et les validations du prévisualiseur. Les candidats et rapports d’origine restent dans leurs dossiers. Une prévisualisation seule ne valide pas le gate. Pour appliquer l’ADR approuvée, utilisez un nouveau dossier et ajoutez `--finalize`.

```powershell
& $python -m scripts.adjudicate_evaluation --run $third --out 'runs\bsa-020-final' --decisions 'runs\bsa-020-adjudication-decisions.json' --openspec $openspec --finalize
```

Le code 0 confirme le gate ADR-005 dans `offline-report.json`. Le code 3 indique un seuil ou un contrôle manqué. Le code 2 indique un blocage de dossier, de preuve ou de protocole. Les scores et codes de sortie du lanceur historique restent disponibles pour comparer les campagnes.

## Validation finale ADR-005

L’archive Windows fournie par l’utilisateur (SHA-256 `2fa06f2eecb7e235f48cd90a6090e72290b3049de91b1d42fd8b98a04fe5bbca`) a été vérifiée le 13 décembre 2026. La validation a repris les six extractions et les six revues à partir de leurs reçus. Une relecture statique indépendante des appels Luna a confirmé les deux branches 409 de B dans chacune des deux répétitions. Le refus d’annulation précède les mutations, et le repli du webhook ne modifie pas l’état. Ces branches sont distinctes des correspondances golden de chaque essai. Les deux répétitions sont comptées séparément.

| Mesure | Résultat |
| --- | ---: |
| Précision sémantique adjudiquée | 36 / 36 · 100 % |
| Rappel golden | 32 / 32 · 100 % |
| Précision golden historique | 32 / 36 · 88,89 % |
| Précision exploratoire historique, extras soutenus par Luna | 33 / 36 · 91,67 % |
| OpenSpec final | 6 / 6 |
| Couverture des statuts et intégrité des sources | 100 % |
| Coût de la réévaluation d’origine | 0,002253 USD estimés pour six revues |
| Nouveaux appels pour la validation finale | 0 |

La [décision d’adjudication](../../benchmarks/adjudications/bsa-020-luna-dual.json) est liée à l’empreinte du paquet `7ffcb9066485e0f29801d9d80e8900227901bc7098a64c1934eeb360bb2b87ad`. Exécuter `scripts.adjudicate_evaluation --finalize` avec l’archive locale et ce fichier pour reproduire le résultat. La commande a retourné 0 avec OpenSpec 2.4.0. Les prédictions, verdicts historiques et golden sont inchangés. Ce résultat porte uniquement sur le corpus courant.
