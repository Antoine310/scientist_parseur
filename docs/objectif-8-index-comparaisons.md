# O8-I et O8-F · Coûts et comparaisons externes

## Contrat préalable du lot

Base #468. Conserver les deux instantanés NBA et les douze requêtes Q6
intégrales, avec les SHA des réponses du parcours initial avant compléments.
Mesurer l'index de consultation, de la lecture du fichier déjà produit
à SignalContext puis PortPaths. Exclure élaboration, fabrication de
l'instantané, démarrage de Python, réseau, transport et inférence.

- I1 · Six processus Linux neufs par architecture, en alternant les
  architectures. Temps mural par phase et pic RSS cumulatif du processus,
  taille du fichier, identités des ports et arcs inverses. Publier chaque
  échantillon et la médiane. Aucun vidage du cache disque.
- I2 · Dans chaque processus, rotation des six questions afin que chacune
  commence une fois. Premier appel puis deuxième passage dans le même ordre.
  Chronométrer la collecte et la sérialisation des réponses, contrôler
  ensuite les empreintes Q6. Ne pas attribuer une variation à un cache
  particulier. Aucun seuil de performance en CI.
- I3 · Pour les préfixes de 1, 2, 4 et 6 questions, comparer un modèle de
  reconstruction à chaque question à une construction mutualisée. Associer
  à chaque question son coût à froid mesuré. Rapporter séparément les
  mesures et les estimations. Pas de mise à jour incrémentale sans oracle
  de reconstruction ni de réutilisation entre deux instantanés.
- F1 · Épingler hdl-kgraph 7b77bab5, examiner le protocole hors ligne et
  qualifier le périmètre réellement exécutable. Conserver corpus, versions,
  dénominateurs et échecs. Aucun lancement d'agent.
- F2 · Vérifier le papier HDLxGraph 2505.15701 et la disponibilité du code,
  des corpus et des dépendances. Distinguer recherche, génération et
  débogage. Préparer les contrôles de comparabilité sans transférer de score.

## #469 · O8-I1 — Mesurer la construction des index de consultation

Base #468 0a141ae5eb3023ee51d2ca9309d6b403472caae8. Six processus neufs par profil. Médianes locales CV32E40P et CVA6 de 86,46 et 158,98 ms, pics RSS médians de 38854 et 55316 Kio. Les graphes ont respectivement 782 et 4108 ports, 693 et 2191 arcs contrôlés dans les deux sens. Cache disque non maîtrisé, élaboration exclue.

Validation locale, actionlint et pytest (4676 passed, 10 skipped in 17.60s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer la première consultation et le second passage à résultat constant.

## #470 · O8-I2 — Chronométrer les consultations Q6 à réponses constantes

Base #469 5ec9ceb0cbe4d5cfa07462b4636f9262004f489b. 144 collectes et sérialisations conformes aux empreintes. Médianes locales des six paires premier et second passages, CV32E40P 1,716 et 1,755 ms, CVA6 3,468 et 3,301 ms. Le second passage peut coûter davantage. Pics RSS médians finaux de 46562 et 60076 Kio.

Validation locale, actionlint et pytest (4677 passed, 10 skipped in 16.30s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Estimer séparément le coût amorti sur les préfixes de questions.

| Questions | CV32E40P reconstruit / conservé (ms) | CVA6 reconstruit / conservé (ms) |
|---|---:|---:|
| 1 | 108,00 / 108,00 | 171,32 / 171,32 |
| 2 | 239,93 / 124,05 | 362,20 / 175,58 |
| 4 | 550,94 / 276,12 | 742,83 / 184,27 |
| 6 | 790,87 / 278,78 | 1105,03 / 189,86 |

Médianes locales I3 des six rotations. Pour chaque rotation, la colonne
reconstruite additionne les paires construction et première question
correspondantes. La colonne conservée additionne une construction et les
durées du premier passage dans ce processus. Les médianes de différences
se calculent avant agrégation. Chaque PR refait sa propre série.
Conserver un index en mémoire pour plusieurs questions du même instantané
est pertinent ici. Ces coûts ne suffisent pas à justifier une persistance
sur disque ou une mise à jour incrémentale après édition du RTL.

## #471 · O8-I3 — Estimer le coût amorti sur les préfixes Q6

Base #470 401417b9e336a38db5b10bca89d353d567b67447. Pour six questions, médiane des économies appariées du modèle local de 512,09 ms sur CV32E40P et 915,16 ms sur CVA6. La reconstruction répétée est modélisée à partir des démarrages mesurés. Pas de généralisation aux éditions du RTL.

Validation locale, actionlint et pytest (4678 passed, 10 skipped in 18.15s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rejouer les témoins externes disponibles de hdl-kgraph hors ligne.
