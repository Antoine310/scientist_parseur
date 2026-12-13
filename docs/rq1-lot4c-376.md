# RQ1 — Correction des listes de case et consultation locale

## #376 — Oracle avant implémentation

L'oracle lit les listes séparées par des virgules du RTL épinglé, puis les
constantes hexadécimales du package, indépendamment du sérialiseur Slang.
Dans cv32e40p_decoder.sv, lignes 1778–1785, 2826–2854, 2859–2878 et
2945–2964, attendre respectivement 32, 92, 62 et 20 étiquettes. Dans
cv32e40p_cs_registers.sv, lignes 529–548, 551–570 et 575–582, en attendre
62, 62 et 29. Comparer les noms, l'ordre, les largeurs et valeurs. Les
359 positions incluent 247 positions absentes des sept préfixes historiques.
Les trois divergences #374 doivent rester visibles dans la mesure v1.

Réparer la vue par une table de branches partagées et des références
depuis les gardes des écritures. Accepter uniquement un préfixe exact
d'une liste dans un case Normal avec littéraux binaires connus ou valeurs
d'enum identifiées et conversion éventuelle de même largeur. Conserver
les refus. Aucun changement de MAX_GUARDS, du graphe ou des dénominateurs.
Ne déduire ni activation ni exécution d'une branche.
