# PR168 — Multiplexeurs à branches littérales sans sélection

Le point de départ est [la clôture #167](https://github.com/Antoine310/scientist_parseur/pull/167#issuecomment-7384157100). La différence d'ensembles sur l'archive 15745892896 retrouve les 290 reçus cœur et les 29 reçus ALU, ainsi que leurs empreintes certifiées.

Le périmètre est une condition ternaire dont la garde est un nom simple et dont les branches sont des noms ou des entiers littéraux directs, éventuellement sous une conversion. Au moins une branche est littérale. Le contrat exige une affectation bloquante simple en continu ou dans `AlwaysComb`, une garde scalaire `logic`, une cible et des noms résolus exactement et des types de résultat identiques, `logic` non signé scalaire ou packed descendant `[N:0]` jusqu'à 64 bits. Les littéraux doivent être non négatifs, de largeur et de valeur vérifiables, avec concordance des annotations de repliement. Les alias entre garde, cible et branche nommée restent hors contrat.

L'oracle a été dérivé par parcours indépendant de l'AST certifié, en interprétant les nombres sérialisés des branches et en comparant les types. Il prévoit 12 admissions et cinq refus sur 17 traces cœur, et deux admissions sans refus sur l'ALU. Les attentes sont de 81 et 38 coordonnées, pour des résidus de 278 et 27 sites. Le rapport décrira le multiplexage local sur entrées binaires, avec la distinction entre la valeur littérale et le bit d'un signal.

La validation doit couvrir les deux orientations de la branche littérale, les deux branches constantes, les refus et un mutant qui inverse la garde. Les entrées X/Z, les gardes composées, les types agrégés, l'exécution et la temporalité restent ouverts.
