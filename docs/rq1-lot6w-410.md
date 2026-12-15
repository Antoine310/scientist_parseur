# 6W — Bilan par configuration et famille

Contrat préalable. Conserver les 27 et 29 familles #398, soit 23145 et 273155 visites. Recalculer leurs dénominateurs par ordinal, les statuts historiques et leurs taux. Superposer les partitions de livraison #401, de rôle des refus #409 et de traversée #408 sans sommer plusieurs dimensions. Calculer indépendamment la sous-population body depuis le recensement. Vérifier l'égalité des ensembles, même si deux substitutions conservent le même effectif.

Le statut historique décrit le contrat de chaque famille dans docs/rq1-lot6h-395.md. La livraison concerne seulement les champs et affectations de rtl_native_sites. Les paires via un port indiquent un rapprochement structurel. Une dimension non mesurée doit être explicitement repérable. Aucune moyenne globale entre ces niveaux de preuve.

## Résultat

Chaque fichier native_balance_v1 contient la répartition historique de toutes les familles. Une valeur null pour delivery ou crossing signifie que la vue ne mesure pas cette famille. Les sous-groupes ajoutés conservent effectif, taux et empreinte des ordres par statut. Les empreintes des rapports amont permettent leur vérification.

| Dimension | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Visites et familles réconciliées | 23145 / 27 familles | 273155 / 29 familles |
| Champs reliés à une déclaration, macros incluses | 42/42 | 10264/10264 |
| Opérandes physiques ou reconstruits | 3800/4169 | 19922/21771 |
| Même propriété sur le corps | 3800/3811 | 19922/20487 |
| Connexions avec paire #408 | 108/782 | 490/4108 |

La dernière ligne dépend de la présence simultanée d'écritures et de lectures locales. Elle ne mesure pas la justesse électrique des connexions. Les 27 et 29 familles inventoriées ne constituent pas un dénominateur de toute la sémantique SystemVerilog. Les absences du frontend restent hors de cette mesure. Aucun score de conservation globale.

Rejouer le workflow CVA6 jusqu'à rq-native-balance. Les entrées sont census, baseline, delivery, adapters et crossings, comparées au sein de chaque configuration.
