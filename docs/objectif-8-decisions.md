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

## Résultats sur les configurations figées

| Mesure | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Sites de départ | 231 | 345 |
| Sites avec chemins locaux | 168 | 260 |
| Refus pour cible partielle | 63 | 85 |
| Groupes instance, processus et cible qualifiés | 79 | 100 |
| Groupes avec chemin sans écriture | 64 | 18 |
| Groupes avec écritures successives sur un chemin | 1 | 0 |
| Sites supplémentaires consultables dans ces groupes | 15 | 11 |
| Combinaisons de bras contrôlées | 2 082 | 412 |

La vue v3 de l'archive `rtlprep-rq-nba-decisions` étend v2 sans changer
son dénominateur. Les 26 sites supplémentaires proviennent du rapport
delivery. Ils restent hors des 576 entrées. L'audit reconstitue la vue
précédente octet par octet. Il compare les listes ordonnées et le dernier
site à une classification par intervalles des bras du rapport branches.
Les combinaisons abstraites incluent des tests inaccessibles ou corrélés.
Les rapports partagent une élaboration. Les trois oracles RTL manuels et
le microcircuit complètent ce contrôle. Aucune preuve du CPU.

## Consultation

Vérifier l'empreinte du certificat. Partir de la requête par nom et reprendre
l'instance et le slot d'un fait edge_nba_if_reached de ce même instantané.
Exemple CV32E40P avec le slot 339 de la ligne 459.

```sh
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --instance cv32e40p_core.ex_stage_i --slot 339
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --stdio
iverilog -g2012 -o /tmp/probe_nba_order scripts/probe_nba_order.sv
vvp /tmp/probe_nba_order
```

En MCP, appeler `rtl_nba_decision(instance, slot)` après `rtl_signal_context`
avec détail. Les clés locales de tests indexent les conditions et leur
position. Chaque chemin énumère uniquement les bras pertinents, les slots
atteints dans l'ordre et le dernier slot ou null. Les RHS et leurs positions
sont disponibles dans writes. Les statuts refused, budget et not_in_view
ne permettent aucune conclusion d'absence. Limites de 48 niveaux imbriqués,
128 chemins par cible et 256 Kio par réponse JSON canonique.
Le microcircuit utilise deux RHS différents et vérifie six échantillons,
dont deux maintiens, une double écriture et un prédicat inconnu.
Conserver les écritures partielles pour une analyse ultérieure par bit.
