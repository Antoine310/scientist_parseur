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

### F1 · Reproduction locale partielle de hdl-kgraph

[Sources et protocole](https://github.com/hdl-tools/hdl-kgraph/blob/7b77bab5b546a0a4bd430bbaa17679401a3f4da6/docs/scale/benchmarks.md).
Arbre de la révision vérifié fichier par fichier contre les empreintes Git.
Python 3.11, uv.lock SHA-256 a64906fd1ba0994c113ab49110565b556d6146bc0cee2793fda721aae21b8206.
Installation isolée des roues avec contrôle des empreintes du verrou.
Le premier essai de résolution combinait deux versions de NetworkX.
Le marqueur Python 3.11 sélectionne 3.6.1. Click 8.4.1, tree-sitter 0.25.2
avec grammaires SystemVerilog 0.3.1, VHDL 1.5.0, C 0.24.2, C++ 0.23.4
et Python 0.25.0. Depuis un répertoire temporaire neuf, avec les sources
épinglées sous src et ces dépendances seules sous lib, lancer hors ligne
chaque commande avec une limite de 60 s.

    export PYTHONPATH="$PWD/lib:$PWD/src/src" PYTHONHASHSEED=0
    python -B -S -m hdl_kgraph bench fidelity --json >fidelity.json
    python -B -S src/scripts/gen_corpus.py generated --files 200
    python -B -S -m hdl_kgraph build generated
    python -B -S -m hdl_kgraph bench context --db generated/.hdl-kgraph/graph.db --json >context.json

Depuis RTLPrep, lancer ensuite python -m scripts.audit_kgraph en passant
les chemins de fidelity.json puis context.json. La CI teste le lecteur et
les contrôles négatifs. Seul le rejeu local exécute le logiciel tiers.

- Fidélité des parents d'instances, 4/4 pour le graphe contre 1/4 pour le
  témoin grep. Les écarts portent sur la macro, une mention textuelle et
  la casse VHDL. Les deux trouvent dup_top malgré les deux définitions
  de dual_leaf. Le bon parent ne résout pas l'ambiguïté.
- Contexte synthétique ASCII de 200 fichiers et 39069 octets. 10 questions
  comptées sur 11, domaines d'horloge exclus pour réponse vide. Estimation
  par plafond de caractères divisés par quatre, maximum de dix fichiers.
  Graphe 25096 contre 18610 pour grep et lecture. Économie médiane 58,16 %,
  économie agrégée −34,85 %. Les deux port-map et la hiérarchie sont perdants.
  La hiérarchie seule coûte 15519 contre 2397. Les cibles dérivent du graphe.
- Le SoC claude_verilog_test de 84 fichiers n'est pas livré avec cette
  révision. Aucun rejeu du chiffre 97,9 %, aucune expérience agent. Pour
  comparer à RTLPrep, figer un corpus commun et des questions indépendantes,
  séparer les langages et remplacer les estimations par un tokenizer commun.

## #472 · O8-F1 — Rejouer les témoins hors ligne de hdl-kgraph

Base #471 7020c7563fc5fb168b6f0acffb2c1dcf8d137fc7. Rejeu local épinglé, quatre parents corrects sur quatre contre un pour grep. Sur le corpus synthétique, 10/11 questions comptées, économie médiane de 58,16 % et surcoût agrégé de 34,85 % avec le tarif heuristique. La CI valide le lecteur. SoC original et agents non rejoués.

Validation locale, actionlint et pytest (4680 passed, 10 skipped in 17.50s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Qualifier la disponibilité des entrées HDLxGraph avant toute comparaison.

### F2 · Comparabilité de HDLxGraph

[Article v2, section IV-B](https://arxiv.org/abs/2505.15701v2), PDF SHA-256
be9b683565f788404cc915ac2e15b4c641bd18f32b069e5b3d996944cf9a3a57.
[Dépôt observé](https://github.com/UMN-ZhaoLab/HDLxGraph/tree/f32c6ae1ec3edddb539caa16cd48e4bd085f4d69).
Après vérification des blobs Git, exécuter python -m scripts.audit_hdlx_inputs
avec le répertoire de cette révision. Contrôle statique local des 15 JSON
et de deux scripts par manifeste. CI sur cas synthétiques. Aucun code tiers
exécuté pour F2. Rien ne garantit que cette révision soit celle de l'article.

| Niveau | Article | Liste consolidée | Entrées des 12 fichiers par projet | Cibles trouvées | Cibles multiples | Couples cible-description exacts |
|---|---:|---:|---:|---:|---:|---:|
| Module | 50 | 50 | 89 | 50 | 2 | 48 |
| Bloc | 100 | 50 | 622 | 50 | 4 | 0 |
| Signal | 200 | 100 | 2706 | 100 | 8 | 95 |

Les colonnes de correspondance comptent les lignes consolidées, par égalité
exacte des chaînes décodées. Les 50 blocs ont un texte de code retrouvé,
mais leurs descriptions diffèrent. Aucune conclusion sur la justesse
sémantique de ces descriptions. Les fichiers par projet ne constituent pas
une reconstruction des 6300 blocs de dix dépôts annoncés dans le papier.

Le lecteur hdlsearch/run_benchmark.py (lignes 567–620 et 1176) attend
description et code, fournis directement pour les blocs seulement. Il
ajoute par défaut les codes cibles à code_db avant indexation. La présence
dans les autres moteurs, notamment Neo4j, doit être vérifiée séparément.
Ne pas présumer que le papier a utilisé ces paramètres. Pour un bras commun,
exiger un inventaire de candidats identique par empreinte, sans ajout de
cibles, et isoler les questions des réponses. Distinguer classement par
identité de site et score par similarité. Publier refus et homonymes.

Le téléchargeur clone 11 dépôts sans SHA, trois noms marqués en attente
figurent déjà dans sa table. Il supprime aussi les dossiers existants.
Il n'a pas été lancé. Le dépôt ne fournit pas la base complète importée.
L'import demande notamment JDK 17+, Mill 0.12.5, Neo4j 5 et Yosys.
Le rapprochement de recherche AST et de parcours DFG est envisageable sur
des modules et signaux résolus. Débogage et complétion demandent des bras
distincts avec leurs propres oracles et budgets. Aucun MRR, résultat de
génération ou classement relatif à RTLPrep revendiqué.

## #473 · O8-F2 — Qualifier les entrées HDLSearch et les conditions de comparaison

Base #472 5d434d03d87e1ac56b2057d40035f55db96f0aa7. Audit statique épinglé, 200 lignes consolidées contre 350 requêtes annoncées dans le papier. Toutes les cibles textuelles sont retrouvées dans les fichiers par projet, dont 14 à occurrences multiples. 143 paires exactes avec description. Aucune exécution HDLxGraph ni inférence.

Validation locale, actionlint et pytest (4682 passed, 10 skipped in 17.40s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-F et G, préparer le corpus commun et son témoin lexical sans ajout de cibles.
