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

## #377 — Conversions et sélections restant refusées

Oracle préalable sur les déclarations des packages et les identités AST
de la #373. Sur 481 conversions sans type qualifié, 477 concernent des
alias ou enum, quatre des tableaux multidimensionnels. Largeurs attendues
pour csr_num_e, PrivLvl_t, FS_t, x_debug_ver_e, fp_format_e, operation_e,
int_format_e respectivement 12, 2, 2, 4, 3, 4, 2. Attendre 128 extensions
de 12 à 32 non signées. Maintenir les 32 extensions de signe ambigu.
Pour les indices, recalcul borné à partir de littéraux et de paramètres
lexicaux uniques. Aucun recours à une valeur repliée comme seule justification.
Rejeter les homonymes, débordements, indices dynamiques et hors bornes.
Ne jamais remplacer un fait #375. Conserver le motif initial pour chaque site.

Résultats locaux sur 1 189 refus ciblés. 477 conversions sur le domaine
binaire, 423 éléments et 87 plages, soit 987 nouveaux faits et 202 refus.
Les largeurs sont contre-vérifiées contre les packages, les positions contre
les valeurs Slang, les littéraux ou les déclarations. Aucun nouvel arc
historique ni traitement des X/Z. Les autres familles de refus restent en
dehors de ce complément. La #375 conserve ses 7 119 refus d'origine.
