# Inventaire des travaux RTLPrep

**296 PR examinées sur une population figée de 592.** Les deux premiers lots sont documentés individuellement. Les deux suivants sont indexés pour la reprise. La PR qui ajoute ces pages reste en dehors de la population.

| Lot | Périmètre | PR | État au 21 décembre 2026 |
|---|---|---:|---|
| [1 · Analyse et requêtes](lot-01.md) | 1 à 149, hors nº 49 | 148 | Inventaire et essais ciblés |
| [2 · Temporalité, preuves et évaluation](lot-02.md) | 150 à 297 | 148 | Inventaire et essais ciblés |
| [3 · Index des travaux](reperage-03-04.md#lot-3) | 298 à 445 | 148 | Titres et statuts uniquement |
| [4 · Index des travaux](reperage-03-04.md#lot-4) | 446 à 593 | 148 | Titres et statuts uniquement |

## Où chercher avant de développer une nouvelle fonction

| Besoin | PR à consulter | Point de vigilance |
|---|---|---|
| Vérifier les entrées de compilation | 1, 257, 262, 265 | Une empreinte limitée aux fichiers déclarés peut manquer un en-tête modifié. |
| Expliquer une sortie | 51, 54, 73, 74, 131, 132 | Un chemin syntaxique ne garantit ni influence ni latence. |
| Identifier la dernière écriture | 130, 195 à 198, 220, 223, 294 | Deux écritures distinctes peuvent produire la même valeur. |
| Évaluer ce qui manque | 102, 126, 154, 176, 245, 286 | Distinguer une valeur nulle, une absence et un refus. |
| Mesurer le contexte utile | 269 à 274, 279, 282, 285, 296, 297 | Séparer coût, disponibilité des faits, exactitude, citations et abstention. |

## Méthode de reprise

Le découpage suit les PR par date de création. Le [point fixe de main](https://github.com/Antoine310/scientist_parseur/commit/0b4ecc218c027f25f62e21e1697e2b7936d26374) est la fusion 438. La [PR 593](https://github.com/Antoine310/scientist_parseur/pull/593) était ouverte lors du relevé. La v6 candidate est une copie de recherche locale distincte. Un chemin partagé entre lots ne vaut pas deux fonctions indépendantes. Les tests, oracles et preuves peuvent servir sans être appelés pendant une projection. Le nombre de fichiers appelés ne mesure donc pas le taux de PR utiles.

Pour le lot 3, reprendre avec la [PR 298](https://github.com/Antoine310/scientist_parseur/pull/298). Relever les fichiers de chaque PR, identifier la branche effectivement testée et vérifier les rôles par des essais ciblés. Examiner en priorité les problèmes de portée des instances générées et les campagnes RQ1 à RQ3. Le bilan final devra aussi vérifier les chemins absents de l’historique des PR et les déplacements de fichiers.
