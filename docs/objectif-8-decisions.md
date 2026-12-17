# Q3 — Décisions locales d'écriture

## Contrat et oracles avant implémentation

Repartir des 576 sites NBA sur front de la #440. Pour chaque instance,
processus et cible simple, reconstituer le corps complet à partir du RTL
physique, des propriétaires et des écritures de delivery. Une vue de port
peut omettre des écritures qui ne lisent pas le port. Refuser les formes
non prises en charge, les accès partiels à la cible et les corps incomplets.

Pour les blocs séquentiels, if/else et NBA sans délai, énumérer les chemins
de contrôle projetés sur la cible. Dans une activation et en l'absence
d'alias, d'effets de bord ou d'autres pilotes, la dernière NBA atteinte
sur la cible entière prévaut. Un chemin sans écriture décrit la contribution
nulle de ce processus. La conservation globale suppose aussi l'absence
de toute autre mise à jour. Un bras else inclut un test indéterminé.
Aucune faisabilité des chemins ni priorité entre processus n'est présumée.

- CV32E40P, rtl/cv32e40p_ex_stage.sv 452–469. La vue de port ne montre
  que la ligne 459 de regfile_we_lsu. Attendre les alternatives 455,
  459, 466 et aucune écriture si les trois tests ne sont pas vrais.
- CV32E40P, rtl/cv32e40p_id_stage.sv. Si les deux if des lignes 1535
  et 1544 sont atteints et vrais, les écritures de mult_operator_ex_o
  sont ordonnées 1536 puis 1545. Même RHS, pas de différence observable
  déduite ni de simultanéité démontrée.
- CVA6, core/controller.sv 265–276. Les écritures 269 et 274 de
  flush_dcache_o sont exclusives et couvrent les deux bras du if.
- Vérifier les chemins avec des valeurs distinctes sur microcircuit,
  contrôler les refus et reconstruire v2 à l'identique.
