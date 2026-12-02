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
