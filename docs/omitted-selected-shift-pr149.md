# PR149 — Décalage arithmétique local d'une tranche hors capture

Ce brouillon dépend de la [#148](https://github.com/Antoine310/scientist_parseur/pull/148). Le site mult 312 du CV32E40P épinglé affecte `clpx_shift_result` avec `$signed(dot_short_result[31:15]) >>> clpx_shift_i`. L'AST exporte une valeur intermédiaire signée de 17 bits suivie d'une conversion à 16 bits. Le site mult 114 contient aussi un décalage après appel. Son argument concaténé sort du contrat de cette PR et reçoit un refus explicite.

Le résultat est une table de coordonnées pour chaque encodage du décalage. La largeur, le signe et la tranche proviennent des déclarations et du même AST que le reçu PR146. La frontière de ce contrat couvre une tranche fixe d'une déclaration packed, un appel intrinsèque `$signed` de même largeur, un montant de décalage non signé borné à quatre bits et une troncature du résultat signé. Les bits de remplissage renvoient à la coordonnée de signe d'origine. Les tables concernent l'évaluation locale avec entrées binaires définies. Les gardes, la portée temporelle, les writers et X/Z restent à examiner.

## Jalon initial

Rejeu Python sur les artefacts post-fusion de la #146. Résultat, un candidat au site 312 avec quatre choix et 64 positions, et un refus au site 114. La fixture, l'oracle exhaustif, les tests, la simulation, les propriétés formelles et la CI restent à construire avant certification.
