# Inventaire des travaux RTLPrep

**592 PR documentées dans quatre lots de 148.** Le périmètre est celui du relevé du 21 décembre 2026. Mise à jour du 22 décembre 2026. La PR documentaire [#594](https://github.com/Antoine310/scientist_parseur/pull/594) est hors périmètre.

| Lot | Périmètre | PR | Travail réalisé |
|---|---|---:|---|
| [1 · Analyse et requêtes](lot-01.md) | 1 à 149, hors nº 49 | 148 | Inventaire et essais ciblés |
| [2 · Temporalité, preuves et évaluation](lot-02.md) | 150 à 297 | 148 | Inventaire et essais ciblés |
| [3 · Instances, décisions et chemins intermodules](lot-03.md) | 298 à 445 | 148 | Lecture fonctionnelle, possibilités de réemploi et limites |
| [4 · Consultation, fidélité et vues compactes](lot-04.md) | 446 à 593 | 148 | Lecture fonctionnelle, possibilités de réemploi et limites |

Les lots 3 et 4 s’appuient sur les changements et les descriptions des PR. Les chiffres cités proviennent des travaux d’origine. Aucun calcul, test, appel à un modèle ou simulation n’a été relancé pour ces deux lectures. Le [relevé historique des titres et états](reperage-03-04.md) est conservé séparément.

## Où chercher avant de développer une nouvelle fonction

| Besoin | PR à consulter | Point de vigilance |
|---|---|---|
| Vérifier les entrées de compilation | 1, 257, 262, 265 | Une empreinte limitée aux fichiers déclarés peut manquer un en-tête modifié. |
| Expliquer une sortie | 51, 54, 73, 74, 131, 132 | Un chemin syntaxique ne garantit ni influence ni latence. |
| Identifier la dernière écriture | 130, 195 à 198, 220, 223, 294 | Deux écritures distinctes peuvent produire la même valeur. |
| Évaluer ce qui manque | 102, 126, 154, 176, 245, 286 | Distinguer une valeur nulle, une absence et un refus. |
| Mesurer le contexte utile | 269 à 274, 279, 282, 285, 296, 297 | Séparer coût, disponibilité des faits, exactitude, citations et abstention. |
| Identifier une occurrence active | 298, 306, 367, 452, 509 | Un même emplacement source peut correspondre à plusieurs instances. |
| Conserver les écritures et les refus | 299, 310, 336, 547, 565, 569 | Une vue limitée aux ports peut omettre des écritures internes. |
| Expliquer un registre | 315, 324, 441, 457, 513, 587, 592, 593 | Distinguer l’état lu, les événements, les écritures et la mise à jour finale. |
| Partager les informations répétées | 376, 444, 449, 493, 578, 588 | Compter les renvois et la légende. Garder les alternatives et leur ordre. |
| Comparer les fiches aux sources | 402, 403, 436, 542, 543, 583, 584 | Comparer le même contenu et préciser si les blocs ont été fournis ou recherchés. |

## Quelles branches consulter

Le découpage suit les PR par date de création. Le [point fixe de main](https://github.com/Antoine310/scientist_parseur/commit/0b4ecc218c027f25f62e21e1697e2b7936d26374) est la fusion 438. La [PR 593](https://github.com/Antoine310/scientist_parseur/pull/593) était ouverte lors du relevé. La v6 candidate est une copie de recherche locale distincte. Un chemin partagé entre lots ne vaut pas deux fonctions indépendantes. Les tests, oracles et preuves peuvent servir sans être appelés pendant une projection. Le nombre de fichiers appelés ne mesure donc pas le taux de PR utiles.

Les lots 3 et 4 contiennent des PR encore ouvertes au 22 décembre. La [#418](https://github.com/Antoine310/scientist_parseur/pull/418) propose une feuille de route distincte. La suite [#439](https://github.com/Antoine310/scientist_parseur/pull/439) à [#584](https://github.com/Antoine310/scientist_parseur/pull/584) développe la consultation et les comparaisons de représentations. La série [#585 à #593](https://github.com/Antoine310/scientist_parseur/compare/0b4ecc218c027f25f62e21e1697e2b7936d26374...868ae0bd946e8f230377dfad30ab060938a77609) repart de la fusion #438 pour travailler sur la projection déterministe d’une instance. Le [lot 4](lot-04.md) présente les limites de taille encore observées et les conditions de réemploi de ces travaux.
