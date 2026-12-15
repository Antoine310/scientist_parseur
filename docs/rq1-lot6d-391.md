# Lots 6D à 6G — Fidélité des constructions RTL

## 6D — Oracle avant projection

Geler les 21771 affectations RV64 et 4169 CV32E40P de #379, adaptateurs
compris. Vérifier la suite ordonnée de tous les tokens syntaxiques contre
la tranche contiguë du lexer physique #388, sans trivia. Utiliser les
coordonnées du premier et dernier token inclus, vérifier séparément les
bornes des deux opérandes et le symbole = ou <= contre isNonBlocking.
Exiger le départ de chaque opérande élaboré à la position syntaxique.
Refuser les formes composées, temporisées et sans syntaxe exploitable.
Une fixture à opérandes inversés doit changer l'empreinte. Une altération
des sources doit bloquer la mesure. La graphie = ne distingue pas à elle
seule une affectation continue d'une écriture procédurale bloquante.

Exécuter scripts.check_rq_native_writes avec les manifestes, les deux
racines CV32E40P et CVA6, la référence #379 et une sortie neuve. L'archive
rtlprep-rq-native-writes conserve l'ordinal par instance, les coordonnées
[fichier, ligne, colonne] de #379 et le SHA-256 de la liste des graphies
JSON compacte. Slang fournit syntaxe et élaboration. La lecture lexicale
séparée reprend #388, y compris la différence de diagnostic NewlineEOF
en lecture directe documentée dans sa certification.

RV64 donne 18287 signes = et 1357 signes <= qualifiés. Restent 1286
absences de syntaxe, 25 formes composées, 106 origines d'opérande non
concordantes, 278 bornes non physiques et 432 suites non identiques.
CV32E40P donne 3370 signes = et 430 signes <=, 358 absences de syntaxe
et 11 origines non concordantes. Seul le premier motif est retenu.
Les bornes rendent le texte récupérable avec le checkout. Ni la valeur
des opérandes ni l'identité de chaque symbole ne sont prouvées.
