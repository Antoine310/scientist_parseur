# PR187 — Catalogue des preuves locales de paires d'écritures

Le catalogue a pour population les 2 415 paires structurelles de #181. Chaque ligne cite la paire d'origine et sa relation syntaxique. Pour les 202 paires ordonnées si les deux sites s'exécutent, le rapport relie dans l'ordre les reçus de #182 à #186 jusqu'au verdict local éventuel. Le producteur exige l'égalité exacte de la population ouverte à chaque étape et rejette les doublons, les disparitions de paires et les réadmissions hors population.

| Disposition | Cœur | ALU |
| --- | ---: | ---: |
| Relation syntaxique sans évaluation sémantique dans cette campagne | 2 213 | 0 |
| Condition locale qualifiée | 22 | 0 |
| Exclusion de co-exécution pour l'élaboration exacte | 86 | 0 |
| Question ouverte parmi les paires ordonnées | 94 | 0 |

L'oracle indépendant recoupe chaque reçu avec les lignes sources et le rapport brut. Il retrouve 78 paires ouvertes dans DECODE et 16 dans FLUSH_WB. L'empreinte du résidu est `22aa654850633e99df82a7a02ae7606625abd7e69024c047c0e78185f34beb8f`. L'empreinte des dispositions des 202 paires est `5f9abf22b4d49fd3c370e1d2e8f2b1961084220ddd422056c7d940d2502327ec`. Le catalogue cite les empreintes des entrées AST, index et dépendances, celles des cinq rapports et les liens de filiation entre rapports.

Le corpus historique et le catalogue des RHS conservent leurs dénominateurs. Ce rapport de réconciliation conserve aussi les questions de priorité, de temporalité, d'exhaustivité des écritures et d'atteignabilité CPU. Aucun nouveau résultat d'exécution ou verdict solveur n'est produit par la réconciliation. Dix tests ciblés et le rejeu Cloud réussissent. La CI jusqu'à l'archive et le contre-audit restent à constater.
