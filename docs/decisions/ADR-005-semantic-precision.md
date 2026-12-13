# ADR-005 · Distinguer précision golden et précision sémantique

**Statut accepté le 13 décembre 2026.** La validation finale applique la décision aux résultats adjudiqués. BSA-020 reste ouverte tant que les preuves de validation ne sont pas disponibles.

## Contexte

La campagne Luna/Luna retrouve les 32 scénarios du golden sur deux répétitions et produit 36 prédictions. La précision golden est de 88,89 %. L’évaluateur soutient également un comportement hors golden, ce qui porte la métrique exploratoire à 91,67 %. Le verdict automatique et la résolution de l’ancre laissent encore à vérifier la condition, les effets et l’unicité sémantique. Les campagnes ont conservé les prédictions de la deuxième campagne pour isoler l’évaluateur lors de la troisième.

## Décision

Adopter Luna pour les deux rôles comme configuration de référence des prochaines validations. Conserver les rapports, modèles et résultats de chaque campagne historique. Conserver les trois métriques à chaque run.

| Indicateur | Numérateur | Dénominateur | Rôle |
| --- | --- | --- | --- |
| Précision golden | Prédictions correspondant à un scénario golden | Toutes les prédictions figées | Suivi historique et comparabilité |
| Précision sémantique | Correspondances golden et comportements supplémentaires distincts, confirmés indépendamment avec preuve | Toutes les prédictions figées | Critère principal à 90 % |
| Rappel golden | Scénarios golden retrouvés | Scénarios golden attendus | Critère à 80 % |

Conserver les contrôles OpenSpec, couverture, intégrité des sources et les autres conditions existantes. Compter une observation une seule fois dans le numérateur par essai. Les doublons, contradictions, preuves insuffisantes et cas non résolus restent dans le dénominateur. Une correspondance golden conserve le contrôle du statut, du chemin et du chevauchement de lignes. Pour un ajout hors golden, exiger une revue indépendante de la condition, de l’effet, de la preuve et de l’absence de doublon avec les autres observations, y compris les correspondances golden.

Sur les 36 prédictions actuelles, 33 confirmations sont nécessaires pour franchir 90 %. Le score de 91,67 % reproduit le calcul du rapport mais reste provisoire tant que le comportement supplémentaire n’a pas été confirmé par l’adjudication. Cette nouvelle métrique ne doit pas servir à entériner rétroactivement une campagne qui a échoué au gate golden.

## Risques et confirmation indépendante

Une revue permissive peut transformer des formulations plausibles en observations soutenues. La séparation des extractions figées, l’adjudication nominative, l’ancrage à la révision Git et la journalisation des doublons réduisent ce risque. La vérification déterministe ne remplace ni la lecture des conditions métier ni la vérification des effets de bord.

Avant de généraliser la décision, utiliser un nouveau corpus synthétique sous la responsabilité d’un auteur indépendant. Prévoir deux petits services, par exemple une réservation d’inventaire et un workflow de remboursement, avec scénarios combinés, mêmes statuts pour effets différents, commentaires obsolètes et cas valides volontairement hors golden. Un autre relecteur prépare le golden et le scelle avant la première extraction. Réserver une variante holdout distincte et exclure ses résultats de tout réglage. Préenregistrer les prompts, modèles, critères, modes de revue et règles de déduplication. Mesurer les deux précisions, le rappel, l’accord des relecteurs, la couverture et les coûts. Garder les données et le golden historiques à l’identique.

## Approbation

L’utilisateur a approuvé la décision le 13 décembre 2026. Luna/Luna devient la configuration par défaut des nouvelles campagnes. Les reprises conservent leur configuration d’origine. La validation finale officielle utilise le mode hors ligne `--finalize` avec des décisions indépendantes et OpenSpec. Exécuter cette validation sur les preuves réelles avant toute décision de clôture.
