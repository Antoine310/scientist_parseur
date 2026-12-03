# PR152 — Pattern structuré packed hors capture

Brouillon empilé sur la [#151](https://github.com/Antoine310/scientist_parseur/pull/151). Dernier site de la population de 13 omissions de la porte historique. Dans `cv32e40p_cs_registers.sv:954`, une affectation bloquante sous `AlwaysComb` construit `mstatus_n` à partir de six champs explicites de `Status_t`.

| Champ | Coordonnées de `csr_wdata_int` | Coordonnées packed de `mstatus_n` |
|---|---|---|
| uie | 0 | 6 |
| mie | 3 | 5 |
| upie | 4 | 4 |
| mpie | 7 | 3 |
| mpp | 11, 12 | 1, 2 |
| mprv | 17 | 0 |

L'identité combine l'alias exact du package, les reçus de tokens de membres du même AST et la résolution de déclaration dans l'instance. Les sélecteurs sont des localparams typés bornés de cette instance. Le champ `mpp` emploie la conversion vers l'enum `PrivLvl_t`, dont les quatre encodages binaires sont déclarés. Le modèle décrit la valeur du pattern au site. Les effets sur les CSR, l'accessibilité du site, les écritures ultérieures, la portée temporelle et X/Z restent à vérifier.

## Jalon initial

Rejeu du producteur sur l'archive #146, un candidat, six champs, sept positions. La validation indépendante, la fixture, les tests négatifs, la simulation, les preuves et la CI restent à construire. Les cinq cibles historiques refusées constituent la prochaine population prioritaire.

## Validation locale

8 tests ciblés et 3 468 dans la suite complète. L'oracle de positions confirme les sept coordonnées et les quatre valeurs enum. Il reconstruit 128 encodages sur le cœur et autant sur la fixture. La simulation de la fixture couvre les mêmes encodages avec variations du garde et des bits ignorés, soit 512 contrôles. Un sélecteur littéral reste en refus explicite sur la fixture. Le modèle binaire Z3 donne un UNSAT et trois témoins SAT pour les permutations ou sélections erronées.

Le runner vérifie sur les mêmes empreintes d'entrée l'union exacte des 13 occurrences de la porte historique couvertes par les rapports #147 à #152. Comptes par producteur, 5, 2, 1, 2, 2, 1. Les cinq cibles refusées et les 2 594 occurrences sans syntaxe de sélection appartiennent à d'autres classes du census. La CI et l'audit du head restent à constater.

```bash
python -m pytest -q tests/test_omitted_structured_pattern_pr152.py
python -m pytest -q
python -m scripts.run_omitted_structured_pattern_pr152 --out reports/pr152
python -m scripts.prove_omitted_structured_pattern_pr152 --out reports/pr152-formal
```
