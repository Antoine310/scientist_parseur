# PR196 — Dernières écritures directes de DECODE sur des scénarios définis

Le contrat utilise l'inventaire #195 avec l'écriture initiale et les 20 sites de DECODE. Il évalue les gardes et les RHS enum à leurs pointeurs élaborés. Les lectures binaires sont fixées dans chaque scénario et les cases évalués supposent au plus une étiquette vraie. Le producteur vérifie que les affectations du bras sélectionné ne visent aucune des lectures modélisées. Il demande une relation d'ordre #181 pour chaque paire simultanément admissible et refuse un ordre incomplet ou incohérent.

Les 25 scénarios couvrent les 21 sites directs comme dernier site dans au moins un scénario. L'oracle source vérifie les 52 étapes de la séquence des affectations et les valeurs enum, empreinte `b5b14c8a9c346b6caf79ad03b46a910d1eefcc56ad693a06b2a3abf3f9c5f151`. Un scénario hors domaine à étiquettes concurrentes est refusé. Les 78 obligations du catalogue restent ouvertes.

Le rapport compare 19 valeurs finales avec les observations Verilator des runs #192 et #193, liées par les empreintes des journaux et des résumés. Il vérifie aussi la correspondance des stimuli observés. Les séquences d'écritures proviennent du modèle. La comparaison de valeurs finales ne prétend pas les observer dans le réel, notamment lorsque deux écritures produisent la même valeur. La fixture Yosys SAT vérifie la priorité d'une écriture bloquante tardive dans un modèle à trois sites et détecte un mutant qui inverse l'ordre.

Neuf tests ciblés et une suite Cloud de 3 774 réussites et dix ignorés passent. Le résultat concerne les scénarios définis dans un processus. La portée des autres processus, la valeur au cycle et les trajectoires CPU restent à établir. CI et contre-audit à constater.
