# PR150 — Sommes modulaires de sélections dans des appels hors capture

Ce jalon dépend de la [#149](https://github.com/Antoine310/scientist_parseur/pull/149). Deux sites du multiplicateur sont concernés. Le site 271 additionne quatre lanes de 18 bits étendues en signe et `dot_op_c_i` modulo 2³². Le site 305 additionne les 32 bits de poids faible de deux lanes de 34 bits et `accumulator`, tous étendus en signe, modulo 2³³.

Le contrat exige un arbre d'additions de largeur signée identique, des appels intrinsèques directs `$signed` et, lorsque la largeur augmente, une conversion signée attestée. Les arguments sont des déclarations entières ou des sélections fixes. Le producteur conserve les termes ordonnés et les coordonnées après extension, avec les pointeurs des reçus PR146. La réassociation est justifiée dans le domaine binaire par l'arithmétique modulaire. Le contrat porte sur le RHS local et laisse ouverts les états X/Z et la composition des causes de chaque opérande.

## Jalon initial

Rejeu sur l'archive #146, deux candidats et 259 positions d'opérandes après extension. Les deux autres sites d'arguments d'appel du multiplicateur, le pattern structuré et les cibles refusées restent au backlog. Tests, oracle de corpus, simulation, formel et CI restent à valider.

## Validation locale

10 tests ciblés et 3 452 au total. Oracle des coordonnées déterminé à partir du RTL épinglé, puis comparaison des sommes modulo 2³² et 2³³ sur 3 250 combinaisons de bornes par corpus. Deux candidats sans refus sur cœur, deux candidats et refus d'une soustraction imbriquée sur fixture. Rejeu PR146 exact. Simulation Verilator/cocotb sur 512 stimuli et 1 024 sorties, avec débordements, signes et hauts bits des lanes. Z3, deux UNSAT et trois SAT avec témoins sur les modèles binaires. La CI et l'audit restent à constater sur le head publié.

```bash
python -m pytest -q tests/test_omitted_selected_sum_pr150.py
python -m pytest -q
python -m scripts.run_omitted_selected_sum_pr150 --out reports/pr150
python -m scripts.prove_omitted_selected_sum_pr150 --out reports/pr150-formal
```
