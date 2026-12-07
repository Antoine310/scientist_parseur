# PR168 — Multiplexeurs à branches littérales sans sélection

Le point de départ est [la clôture #167](https://github.com/Antoine310/scientist_parseur/pull/167#issuecomment-7384157100). La différence d'ensembles sur l'archive 15745892896 retrouve les 290 reçus cœur et les 29 reçus ALU, ainsi que leurs empreintes certifiées.

Le périmètre est une condition ternaire dont la garde est un nom simple et dont les branches sont des noms ou des entiers littéraux directs, éventuellement sous une conversion. Au moins une branche est littérale. Le contrat exige une affectation bloquante simple en continu ou dans `AlwaysComb`, une garde scalaire `logic`, une cible et des noms résolus exactement et des types de résultat identiques, `logic` non signé scalaire ou packed descendant `[N:0]` jusqu'à 64 bits. Les littéraux doivent être non négatifs, de largeur et de valeur vérifiables, avec concordance des annotations de repliement. Les alias entre garde, cible et branche nommée restent hors contrat.

L'oracle a été dérivé par parcours indépendant de l'AST certifié, en interprétant les nombres sérialisés des branches et en comparant les types. Il prévoit 12 admissions et cinq refus sur 17 traces cœur, et deux admissions sans refus sur l'ALU. Les attentes sont de 81 et 38 coordonnées, pour des résidus de 278 et 27 sites. Le rapport décrira le multiplexage local sur entrées binaires, avec la distinction entre la valeur littérale et le bit d'un signal.

La validation doit couvrir les deux orientations de la branche littérale, les deux branches constantes, les refus et un mutant qui impose la branche fausse. Les entrées X/Z, les gardes composées, les types agrégés, l'exécution et la temporalité restent ouverts.

## Validation locale

Le rejeu sur les octets d'entrée de l'archive #167 confirme les admissions, les cinq refus, les coordonnées et les deux nouvelles empreintes. L'oracle compare 194 valeurs de mot sur le cœur et 84 sur l'ALU. Le sous-inventaire compte 2 316 admissions sur 2 594 pour le cœur et 106 sur 133 pour l'ALU.

Slang v12.1, 10 tests Python ciblés et Verilator/cocotb ont validé la fixture. La simulation vérifie 96 sorties sur les 32 couples garde/mot. Yosys SAT vérifie les sorties combinatoires de la fixture sur tout ce domaine binaire. Le mutant qui impose la branche fausse est réfuté par `select_i = 1`. Le site NBA de contrôle reste en refus. La suite intégrale est confiée à la CI selon le protocole de reprise.
