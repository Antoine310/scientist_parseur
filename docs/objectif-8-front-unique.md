# Q8 — Qualification locale des contrôles à front unique

Référence [Q7](objectif-8-benchmark.md) gelée au commit 18264a7.
Accepter uniquement un reçu natif unique et apparié couvrant exactement
les cinq tokens du contrôle initial avec identifiant simple. Vérifier
le fichier, les positions, le condensat du reçu complet et la polarité.
Conserver les slots, le processus, les refus complexes et les contrôles
secondaires. Rejouer le pilote sans changer les questions ni les oracles.

Oracle de priorité local dérivé de relay.sv avant correction.
Dans capture, pour (take, clear) = 00, 01, 10, 11 les listes ordonnées
de lignes sont [], [4], [3], [3,4]. Dans publish, send donne [] ou [17].
Une liste vide signifie aucune écriture locale sur ce chemin. Le dernier
élément désigne la dernière NBA du processus pour y si le chemin est
suivi. Ni accessibilité, ni arbitrage global, ni preuve de maintien.
