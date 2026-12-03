# PR165 — Portes binaires directes sans sélection

Base main `5867efc98e9ceb6af86367e89e42e4416364c776`, fusion #164 autorisée après [contre-audit CI](https://github.com/Antoine310/scientist_parseur/pull/164#issuecomment-7379081316) et [reproduction locale](https://github.com/Antoine310/scientist_parseur/pull/164#issuecomment-7381312635). Le contrôle post-fusion #164 reste distinct.

## Contrat et oracle

Relevé indépendant de l'archive #164 15720054437 : 30 formes binaires à deux noms sur le cœur, six sur l'ALU dans les résidus 342/43. Attentes : 25 et six admissions, 280 et 164 coordonnées de sortie; quatre refus de contexte séquentiel et un paramètre non résolu comme signal. Résidu attendu 317/37. Ce sont des attentes, pas des résultats d'exécution.

Affectation simple bloquante continue ou AlwaysComb, deux noms exacts et cible exacte distincte des sources, types identiques logic scalaire ou packed descendant non signé [N:0], largeur bornée à 64. Les opérandes aliasés, les paramètres, constantes repliées, conversions, compositions et types non pris en charge restent hors contrat ou en refus. Opérateurs &, |, ^, && et ||; les deux derniers uniquement scalaires. Les coordonnées associent deux bits d'entrée à une sortie et une table de vérité binaire; ce ne sont ni des copies ni des arêtes du graphe. Aucune conclusion sur la faisabilité, priorité, horloge (y compris les sites de clock gate), X/Z, temporalité, influence globale, valeur finale ou équivalence CPU.

## Validation prévue

Réconciliation exacte des rapports #156–164 avec les mêmes AST/index/graphe; empreinte du résidu #164 vérifiée. Oracle figé fichier/ligne, noms, opérateur, largeur et refus, puis comparaison numérique indépendante sur mots zéro, tout-un, single-hot et single-cold. Fixture combinatoire cinq admissions, une composition hors périmètre et une affectation NBA refusée. 1024 vecteurs, 6144 contrôles en simulation; Yosys SAT sur le RTL de la fixture comparé à un modèle par bit utilisant des mux et une inégalité. Mutant inversant le résultat AND lorsque select_i=1. Aucun résultat de preuve du RTL original du CPU.

Dette PR165-GATE-SCOPE-01 : compositions, paramètres, alias, conversions, contextes séquentiels, états X/Z et sémantique de contrôle. Autres dettes et axes A–K maintenus. CI et reproduction locale à constater. Pour réutiliser les deux worktrees locaux antérieurs, passer --reports-root pour #156–163 et --pr164-reports-root pour #164, avec le même --reference d'origine. Les empreintes des trois entrées et les rapports frères restent vérifiés.
