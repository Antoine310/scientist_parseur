# H20 · De la couverture des processus à la comparaison contrôlée

## Référence avant mesure

Base [#557](https://github.com/Antoine310/scientist_parseur/pull/557#issuecomment-7868524055).
Conserver les périmètres H19. [Inventaire](../scripts/h20_reference.py)
indépendant du compilateur par identifiant de configuration, population,
instance et ordinal natif. Frontal commun slang 12.1.0. Les occurrences
d'instances distinctes restent distinctes, même à texte identique.

| Périmètre | Processus | always_comb | avec case | avec for | avec for imbriqué |
| --- | ---: | ---: | ---: | ---: | ---: |
| CVA6 RV64, trois instances | 49 | 14 | 4 | 8 | 0 |
| CV32E40P, cœur | 127 | 66 | 52 | 0 | 0 |

Les familles peuvent se recouvrir. Conserver les 96 autres processus hors
du compilateur combinatoire, y compris les 29 Always de CVA6. Pour chaque
always_comb, comparer les écritures trouvées à la visite indépendante du
corps, enregistrer la règle ou le premier obstacle. Ne pas appeler ce taux
une mesure de fidélité. Chaque nouvelle admission devra être confrontée
à un oracle local. Les refus, les mesures H18 et la réserve du lot 7
restent distincts.

Ensuite étendre la grammaire sur les obstacles observés. En l'absence de
boucle imbriquée dans ces deux sous-ensembles, tester ce transfert à part.
Enfin préparer des questions indépendantes avec des témoins brut, ciblé
et structuré, sans inférence ni consultation du corrigé par l'extracteur.
