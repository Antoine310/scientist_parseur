# 6S — Distinguer les branches répétées par processus

Contrat avant exécution. Garder les désaccords #405 intacts. Reconstituer pour chaque écriture litigieuse tous les candidats physiques #392. Identifier le processus de chaque condition par parcours des corps élaborés, sans consulter l'appartenance de l'écriture à une branche. Comparer à l'ordinal du processus de l'écriture déjà publié par #393. Exiger une plage de processus qualifiée pour chaque candidat et la cible. Retenir les bras du même processus seulement si chaque plage et polarité est représentée exactement une fois et si l'ensemble non vide rejoint le résultat AST #405. Aucune sélection par proximité.

Oracle sur deux voies generate avec la même affectation sous if et else. Quatre écritures litigieuses, deux par processus, quatre liens attendus avec polarités yes, no, yes, no. Refuser les propriétaires manquants, les duplications au sein d'un processus et les désaccords persistants.

## Résultat sur les deux configurations

| Configuration | Écritures distinguées | Liens supplémentaires | Écritures avec branche après union | Liens après union |
|---|---:|---:|---:|---:|
| CV32E40P | 114/114 | 237 | 1845 | 4046 |
| CVA6 RV64 | 6/6 | 6 | 4705 | 9788 |

L'union disjointe porte sur les écritures ayant au moins un bras if physiquement qualifié. Les autres écritures peuvent relever d'un case, d'une condition non qualifiée ou d'un autre mécanisme. Aucun taux global de complétude, d'exécution ou d'influence ne s'en déduit. Les comparaisons partagent le frontend Slang. L'appartenance structurelle ne tranche ni les priorités ni l'atteignabilité.

Le rapport native_scoped_branches_v1 conserve par instance et ordinal les processus candidats, le processus de l'écriture et les couples condition/bras retenus. Les statuts unknown_process, ambiguous et ast_disagreement restent sans lien. Rejouer le workflow CVA6 jusqu'à rq-native-scopes avec les entrées #391, #392, #393, #405 et le recensement de même configuration.
