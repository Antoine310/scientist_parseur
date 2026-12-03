# PR164 — Négations directes sans sélection

Base main `dbed115728e47c6113f19b0eb951abd7915b77d0`, [clôture #163](https://github.com/Antoine310/scientist_parseur/pull/163#issuecomment-7376983617). Relevé exploratoire indépendant dans l'archive post-fusion 15711856980 : 18 RHS unaires résiduels cœur et 7 ALU. 15 formes directes cœur, 5 ALU; 114 et 104 positions inversées attendues. Les trois refus cœur et deux ALU restent hors contrat (réduction d'une expression, inversion d'une composition, réduction imbriquée). Les nombres sont des attentes à vérifier, pas une certification du producteur.

## Contrat

Affectation simple bloquante continue ou AlwaysComb; source et cible nommées résolues exactement, types identiques logic scalaire ou vecteur descendant non signé [N:0], largeur bornée à 64. Négation logique uniquement scalaire; complément bit à bit pour le vecteur. Pas de constante repliée, pas de self-inversion, pas de conversion ni de composition. Correspondances inversées et table binaire, pas de paires de copie. Les refus restent explicites. Aucun ID flat ou arête historique ajouté. Valeurs locales à l'évaluation du RHS; pas de faisabilité des gardes, priorité, temporalité, influence globale, valeur finale, X/Z ou équivalence du cœur.

## Validation prévue

Rejouer les rapports frères #156–163 sur les mêmes octets (AST, index, graphe), reconstruire exactement le résidu #163 et comparer son empreinte avant toute admission. Oracle de corpus figé par fichier/ligne, noms, opérateur, largeur, et refus. Vérifier les coordonnées par reconstruction numérique sur mots zéro, tout-un, single-hot et single-cold. Fixture distincte, trois négations directes et une composition refusée; 512 vecteurs binaires, 2048 contrôles simulés. Yosys SAT sur le RTL de la fixture avec comparaison arithmétique indépendante et mutant révélable par select_i=1. Les preuves ne concernent pas le RTL original du processeur. CI et validation locale à constater.

Résidu attendu : 342 cœur, 43 ALU; union attendue 2252/2594 et 90/133. Dette PR164-INVERSION-SCOPE-01 : compositions, réductions, signe, états X/Z et contexte d'exécution. Les dettes antérieures restent ouvertes.
