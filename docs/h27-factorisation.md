# H27 · Conditions et citations à contenu constant

Départ [#576 certifiée](https://github.com/Antoine310/scientist_parseur/pull/576#issuecomment-7878214545)
à `e08eab484515443f8db786052a2761f181609b7e`. Mesurer le coût d’une
représentation que l’on peut développer sans le RTL. Aucun gain présumé.
Ne changer ni le compilateur historique, ni les statuts, ni la sélection
des témoins. Aucun accès aux corrigés de la réserve, aucune inférence.

## A · Critères avant génération

Retrouver les **deux** reçus de [H20](h20-processus.md), leurs empreintes
et tous les messages. Pour les huit circuits publics et les trois blocs
CVA6, conserver intégralement A fichier numéroté, B ciblé et R équations
et lignes ou repli. La question et les hypothèses restent communes. La
nouvelle vue F associe chaque valeur et sa ligne sous une seule condition,
dans l’ordre de priorité. Inclure la légende dans le coût. Aucun raccourci
choisi en fonction du gagnant. Garder les deux replis casez identiques à R.

Le témoin est le message R exact produit par H20, antérieur à F. Exiger
un lecteur indépendant sans RTL, capable de développer F vers R octet
pour octet, y compris les parenthèses, citations et l’ordre des sorties.
Rejeter perte, troncature, substitution de ligne, changement de valeur
ou de priorité. Vérifier également l’identité de toutes les références
A et B. Reprendre les oracles H20 pour les équations ainsi récupérées.
Rien dans ce contrôle n’établit que le modèle saura lire la notation.

Publier les tokens cl100k_base par message complet, totaux séparés par
panel, économies, ex æquo et surcoûts contre B et R. Mesurer temps de
construction, lecture et taille en octets. Séparer les mesures variables
des empreintes déterministes. Les trois blocs CPU sont rétrospectifs.
Les variantes appariées ne sont pas indépendantes.

## B · Changement d’échelle

Sur les deux configurations H25, conserver les 428 processus et 8 020
écritures, y compris les 298 refus du parcours H26. Mesurer les coûts
d’une demande isolée et groupée à contenu constant, avec et sans partage
du contexte de contrôle et des citations. Vérifier les clés, la provenance,
les actions, les limites et la reconstruction sans accès implicite.
Séparer le coût de sélection de celui de la représentation. Décrire les
besoins révélés par les essais avant de figer les benchmarks H28.

### Témoin et lecteur avant compactage

Le rejeu du contrat f34ac88 retrouve les empreintes des reçus H20
`547244f29a72d50622739ac79d6e04c548e443a426b5b362c86477e20ef0082f`
et `bd089298cabd30293ab9eeea5cced3123f94baa3831a967f8f4bf579dedcc7cd`.
Le [lecteur autonome](../scripts/h27_expand.py) reçoit seulement le
message et l’empreinte publique du témoin R pour contrôler la restitution.
Il n’accède ni aux corrections, ni aux équations de référence, ni au RTL.

Dans F, une ligne par sortie, les choix sont séparés par un point-virgule.
Une garde suivie de `=>` s’applique simultanément à la valeur et à la
ligne après `@`. Le dernier choix est inconditionnel. Une condition
interne à une valeur reste dans l’expression quand elle ne change pas
la ligne gagnante. Les deux replis restent du texte brut explicite.

### A · Résultats

[Le producteur](../rtlprep/priority_pairs.py) partage le prédicat de
la valeur et de la ligne tant qu’ils sont identiques. Il conserve les
choix de donnée internes lorsque le numéro de ligne est fixe. Exemple
de lecture, `y=b=>d[2]@7;a=>d[1]@6;d[0]@5`. Si b est vrai, la
ligne 7 gagne même lorsque a est vrai. Le dernier choix est le défaut.
Cette grammaire est limitée aux paires scalaires R du protocole.

| Question incluse, cl100k_base | A | B | R | F |
|---|---:|---:|---:|---:|
| Sélection 0 | 203 | 174 | 206 | 188 |
| Sélection 1 | 204 | 175 | 208 | 190 |
| Ordre 0 et 1, chacun | 185 | 156 | 173 | 172 |
| Temporaire 0 | 177 | 148 | 148 | 162 |
| Temporaire 1 | 178 | 149 | 149 | 163 |
| Joker 0, repli | 185 | 156 | 166 | 166 |
| Joker 1, repli | 186 | 157 | 167 | 167 |
| **Huit circuits publics** | **1 503** | **1 271** | **1 390** | **1 380** |
| CV-X-IF | 28 127 | 192 | 203 | 171 |
| FLU | 10 097 | 83 | 78 | 89 |
| Multiplicateur | 2 131 | 224 | 290 | 209 |
| **Trois processus CVA6** | **40 355** | **499** | **571** | **469** |

Face à B, F demande 109 tokens supplémentaires sur les circuits
(+8,58 %, huit défaites) et en économise 30 sur CVA6 (−6,01 %,
deux gains et une défaite). Face à R, F économise 10 puis 102 tokens.
Sur FLU la légende et la notation coûtent plus que la répétition
évitée. Sur le pilote, R occupe 4 143 octets et F 4 217. Sur CVA6,
R en occupe 1 889 et F 1 566. Ne pas déduire le signe d’une variation
de tokens d’une variation d’octets. La comparaison A contre F mélange
sélection et représentation.

Le [rejeu](../scripts/h27_pairs.py) vérifie les reçus H20 par empreinte
avant lecture des 33 messages. Onze messages reconstruits identiques
aux onze R. Les six paires simulées sur les circuits couvrent 1 536
entrées binaires. Sur les 512 autres entrées, la simulation porte
seulement sur la valeur RTL des deux replis. Les trois propriétés SAT
sur extraits CVA6 et les trois réfutations avec rejeu Icarus sont
reproduites sur les R de référence. Le lien avec F est l’identité
des octets après lecture, sans interprétation matérielle de la légende.

Construction des références avec les contrôles historiques inclus,
1,20 s et 16,94 s lors de cette exécution. Pour chaque message en
mémoire, 31 mesures du passage R vers F puis de la restitution avec
contrôle SHA-256. Médiane des médianes de construction puis d’accès
en microsecondes, 13,19 et 7,44 sur le pilote, 25,15 et 13,58 sur
CVA6. Replis inclus. Hors E/S, tokenisation et inférence pour ces
micro-mesures. Les temps restent dans times.json. Leurs variations
ne déterminent aucune admission.

```sh
python -m scripts.h27_pairs RAPPORTS CVA6 ARCHIVE_CL100K DOSSIER_NEUF
python -m pytest -q tests/test_h20* tests/test_h26* tests/test_h27*
```

123 tests ciblés réussis. Empreinte de pairs.json
`25e3d92e28789c99d07baa562e4908c00c9e58de1f10ce854641c2533873be30`.
Les questions H20 sont publiques et connues. Aucune conclusion
sur la réussite ou le coût complet d’un modèle.

## B · Protocole avant mesure sur les 428 processus

Base #577 491b7d1. Réutiliser les deux vues d’écritures [H25](h25-livraison.md),
identifiées par leur SHA-256. Vérifier les 8 020 clés avec le parcours
ascendant H23 indépendant du format de stockage. Attendre 2 328 et 5 692
écritures, 66 et 362 processus, 48 et 250 refus H26. Garder séparément
les 405 refus initiaux. Préserver les contrôles de boucle, le rôle de
chaque branche, les choix case, les actions et leur rattachement. Chaque
demande contient le même en-tête d’identité et de limites.

- D contient une écriture et ses actions par ligne. G regroupe les actions
  une seule fois dans le processus. P partage en plus les positions,
  en-têtes et étiquettes des contrôles, avec référence et rôle par usage.
- Exiger pour G et P la restitution exacte de D. Comparer les messages
  JSON UTF-8 canoniques, colonnes et dictionnaires inclus, sans couche
  de transport. Contrôler chaque bloc complet et chaque écriture isolée.
  Pour cette dernière, partir de la clé connue et activer exclusivement
  les contrôles nécessaires à l’écriture et aux actions du processus.
- A fournit le fichier entier numéroté, B toutes les lignes du bloc.
  La plage provient des premier et dernier tokens H23 sur la source
  épinglée. Les trois divergences lexicales H21 restent signalées.
  A et B contiennent du RTL. D, G et P contiennent les connaissances
  choisies de H25. Seules les comparaisons entre D, G et P imposent la
  même information, sans promesse de reconstruction des octets RTL.
- Compter les tokens cl100k_base à froid par demande, sans troncature,
  ainsi que les octets, les cas où P coûte davantage et les dépassements
  d’un budget illustratif de 4 096 tokens. Cette unité diffère du plafond
  en octets de H25. Séparer temps de préparation, de sélection et de
  restitution. Ne pas additionner des parcours qui se recouvrent.
- Préserver les résultats des deux configurations séparément et traiter
  explicitement les contre-performances constatées. Ni nouvelle
  sémantique matérielle ni nouvelle mesure de transport MCP dans B.

### B · Référence et protocole de restitution

Après 9ac0760, [la référence](../scripts/h27_reference.py) vérifie le
recensement et remonte les chemins sur l’AST du frontal commun. La vue
H25 est décodée avant le partage. Le contrôle porte sur les opérandes,
le site de l’opérateur, le chemin ordonné de chaque écriture et les
actions rattachées. La liste triée des blocs normalisés donne les
empreintes suivantes avant facteur de partage.

- CV32E40P `b16cd6587d8241ba0c6de22b8b17bf9fea4717de8c5a08da5ce0db8abc88044a`
- CVA6 RV64 `c5f211e0655291ac3f412cc618c7afd902789a0173b5682e2cd73ccc80c9e188`

[Le lecteur](../scripts/h27_reader.py) reconstruit les colonnes D, répète
les actions et vérifie le SHA-256 du résultat. La table est locale à la
sélection. Chaque entrée regroupe position, en-tête et étiquettes. Le
rôle reste au point d’emploi. Les références commencent à zéro dans
l’ordre de première apparition, sans trou ni entrée inutilisée.

### B · Résultats et coût d’accès

Le [sélecteur de processus](../rtlprep/control_sharing.py) se construit
sur le catalogue vérifié. Il renvoie le contexte du bloc ou d’une seule
clé avec ses actions, son statut et le nombre total d’écritures. Une
limite en octets trop basse provoque un refus explicite. Le rôle d’une
garde reste local à l’emploi, y compris si deux branches partagent un
en-tête. Le contenu ne suffit pas à décider de leur exécution.

Le [banc](../scripts/h27_contexts.py) vérifie G et P contre D sur les
428 processus puis sur les 8 020 demandes isolées, soit 16 896
restitutions exactes. L’identité de configuration, le fichier, les
coordonnées du bloc et les statuts font partie du coût. A et B reprennent
cet en-tête puis du RTL numéroté. Pour les demandes isolées seules les
trois vues d’écritures sont comparées. Aucune question en langage naturel
ni enveloppe API dans ces totaux.

| Demandes | A | B | D | G | P |
|---|---:|---:|---:|---:|---:|
| 66 blocs CV32E40P | 964 946 | 90 988 | 1 088 375 | 1 086 139 | 152 863 |
| 362 blocs CVA6 | 2 454 190 | 284 246 | 3 553 088 | 2 885 509 | 443 122 |
| 2 328 clés CV32E40P | — | — | 1 457 889 | 1 459 028 | 1 502 920 |
| 5 692 clés CVA6 | — | — | 4 446 435 | 4 451 185 | 4 202 376 |

P économise 87,16 % des tokens de D et 84,99 % de G sur le total des
blocs. Les gros décodeurs pèsent fortement. P est moins cher que B dans
**7 blocs sur 428** et coûte 58,83 % de plus au total. Sur les clés
isolées, P gagne contre D dans seulement 419 cas, tous sur CVA6, pour
une économie totale de 3,37 %. Les 7 601 autres coûtent davantage.
Aucune égalité dans ces comparaisons. Les compteurs en octets et les
coûts par clé restent dans le rapport.

| Préparation et accès, ms cumulées | CV32E40P | CVA6 |
|---|---:|---:|
| Référence et vérifications | 1 761,54 | 10 238,42 |
| Construction des index | 12,99 | 89,96 |
| Lecture P par bloc | 68,75 | 142,63 |
| Restitution vérifiée par bloc | 70,82 | 213,68 |
| Lecture P par clé | 150,89 | 380,43 |
| Restitution vérifiée par clé | 302,29 | 761,36 |

Un passage local en mémoire, hors tokenisation pour ces temps. Les
mesures incluent le coût de sérialisation des lectures. Le lecteur a
ensuite été durci sur une action mal formée. 144 tests ciblés réussis.
Rejouer les mesures déterministes sur le head final.

**Besoin constaté.** P dépasse 4 096 tokens sur 14 blocs et sur 174 clés
isolées. Toutes ces clés proviennent de deux processus de csr_regfile.sv,
173 à la ligne 412 et une à la ligne 1011. Les listes case sont encore
explicites. Tester une écriture réversible plus proche du texte, sans
éliminer les alternatives non choisies. Garder P et B comme témoins.

### Reproduire B

Mettre dans VUES les reçus 562, 564, 565 et 576 de la même configuration
sous les noms N.json. Le fichier cible doit être neuf. Les fichiers
.catalogue et .times sont produits à côté, sans être commis.

```sh
python -m scripts.h27_reference RAPPORTS RACINE DESIGN VUES
python -m scripts.h27_contexts RAPPORTS RACINE DESIGN VUES ARCHIVE_CL100K SORTIE.json
python -m pytest -q tests/test_h25* tests/test_h26* tests/test_h27*
```

Recevoir un bloc ou un slot en Python avec
`open_process(octets_catalogue, empreinte, instance, processus).read(slot)`.
Omettre le slot pour le bloc. Empreintes du relevé de coûts par clé,
CV32E40P puis CVA6.

- `10e554b63ae1ce98dcafbf5c5dc67835fdca4fb9cfad29270ddff6cdfee5357c`
- `d021787c93d27a0ad79b41a0199724afffad6248943c14baca30e8514b44f011`

## C · Besoin révélé par les listes case

Base #578 6f7d7e1. Les 174 dépassements isolés sont concentrés dans
deux blocs CSR contenant respectivement 90 et 77 alternatives pour
les gardes observées. Conserver intégralement ces choix, même lorsque
le rôle du chemin est déjà connu. Les 428 et 8 020 demandes de B sont
gelées par empreinte. Aucun entraînement sur la réserve.

Essayer une seule notation Q, appliquée sans choix adaptatif. Dans les
colonnes de tokens de P, joindre les mots par un espace lorsqu’il n’y a
aucune ambiguïté. Sinon conserver le tableau original. Garder les
positions et les rôles explicites. Exiger une expansion exacte Q vers
P puis D sur chaque clé, avec validation distincte des deux empreintes.
Compter la légende de lecture et les contre-performances, y compris
devant B pour les blocs. Ne pas remplacer un token vide ou inconnu.

Prévoir un accès borné pour les contextes trop longs. Pour une demande
qui dépasse encore 4 096 tokens, vérifier aussi un transport paginé
sans perte. Compter les messages, les tokens des enveloppes et le coût
total. Refuser toute conclusion sur une page incomplète. Aucun tronquage,
aucun classement selon le contenu d’une réponse attendue. Le coût des
messages ne constitue pas un résultat de modèle.

### C · Lecteur et ordre des fragments

[Le second lecteur](../scripts/h27_lexical_reader.py) dépend de la
bibliothèque standard. Seules les listes de mots des opérandes, actions,
en-têtes et étiquettes sont éligibles. Les listes vides, tokens vides
ou contenant un blanc restent littéraux. Pour un transport fragmenté,
l’ordre, la position de départ, la taille complète, le dernier fragment
et l’empreinte externe sont contrôlés avant restitution. Ces fragments
doivent être réassemblés chez le client. Ils ne sont pas interprétables
comme des réponses autonomes.

### C · Notation réversible

Le [producteur](../rtlprep/lexical_context.py) conserve les chaînes à
espace et les listes vides sous forme littérale. La convention de
lecture est fournie dans chaque charge Q. Aucun espace ne sert à
fusionner deux tokens d’origine. Un libellé de la forme
`["riscv","::","CSR_FRM",":"]` devient `"riscv :: CSR_FRM :"`.
La notation respecte les limites lexicales du témoin. Elle ne prétend
pas reproduire les commentaires ou les blancs de la source.

[Le banc](../scripts/h27_lexemes.py) exige la clé de chaque écriture
dans l’ordre prévu et les empreintes des deux messages antérieurs.
[La commande](../scripts/h27_select.py) charge le catalogue authentifié,
sélectionne l’écriture ou le processus puis restitue le résultat complet
ou des fragments ordonnés. Elle refuse une clé inconnue. Les temps de
chargement du catalogue ne sont pas inclus dans le coût de sélection
sur index résident. Aucun routage automatique entre les formats.

```sh
python -m scripts.h27_lexemes RAPPORTS RACINE DESIGN VUES ARCHIVE_CL100K RELEVE_B.json SORTIE.json
python -m scripts.h27_select cva6-rv64 R.catalogue ARCHIVE_CL100K cva6.csr_regfile_i 542 DOSSIER_NEUF --slot 610
python -m scripts.h27_select cv32e40p C.catalogue ARCHIVE_CL100K cv32e40p_core.id_stage_i.decoder_i 190 AUTRE_DOSSIER_NEUF
```

Les deux exemples ont été exécutés. Le premier donne un contexte de
3 688 tokens au lieu de 4 956, avec les 90 alternatives. Une tentative
avec le mauvais processus 0 a été refusée. Le second donne 19 fragments,
72 348 tokens de transport pour 68 491 tokens de contenu. Les fragments
sont des chaînes JSON avec décalage d’octet, taille et empreinte.
Aucune coupure ne permet une lecture partielle validée. La stratégie
réduit une fenêtre jusqu’à respecter le budget, sans supposer la
monotonie du nombre de tokens. Le nombre de fragments n’est pas optimal.

### C · Bilan après dc367f6

| Sélection | P | Q | Q après transport | Q moins cher que P | Égalité | Q plus cher |
|---|---:|---:|---:|---:|---:|---:|
| 66 blocs CV32E40P | 152 863 | 139 000 | 144 561 | 64 | 0 | 2 |
| 362 blocs CVA6 | 443 122 | 388 773 | 395 601 | 358 | 1 | 3 |
| 2 328 clés CV32E40P | 1 502 920 | 1 293 099 | 1 293 099 | 2 023 | 25 | 280 |
| 5 692 clés CVA6 | 4 202 376 | 3 478 303 | 3 478 303 | 4 189 | 63 | 1 440 |

Les 8 448 retours Q vers P, puis P vers D, concordent octet par octet.
Le coût cumulé du contenu baisse de 11,45 % pour les blocs et 16,37 %
pour les sélections isolées, face à P. Les 174 dépassements isolés
disparaissent tous, sans nouveau dépassement. Maxima sur une écriture,
1 913 et 3 688 tokens, avant question et consigne. Les grands blocs
restent coûteux. Quatre blocs CV32E40P et huit CVA6 nécessitent au total
66 fragments. Après réassemblage, leur contenu dépasse encore 4 096
tokens. Les autres blocs sont envoyés directement. Ne pas confondre
limite de transport et fenêtre de contexte du modèle.

**Résultat négatif face à B.** Les 428 blocs Q représentent 527 773
tokens contre 375 234 pour le RTL ciblé (+40,65 %). Seuls deux blocs
CV32E40P et dix CVA6 coûtent moins dans Q. Aucun ex æquo. Avec le
transport, Q atteint 540 162 tokens. Cette comparaison porte sur
l’annotation structurée du bloc contre le bloc source. Elle est
distincte des paires de valeurs et lignes testées en A.

| Opération sur index résident, ms cumulées | CV32E40P | CVA6 |
|---|---:|---:|
| Blocs, lecture P puis transformation Q | 67,05 + 29,42 | 139,31 + 84,79 |
| Blocs, contrôle des deux retours | 117,76 | 332,91 |
| Clés, lecture P puis transformation Q | 133,96 + 239,45 | 380,43 + 574,39 |
| Clés, contrôle des deux retours | 596,05 | 1 561,70 |
| Fragmentation des seuls blocs trop longs | 100,52 | 115,46 |
| Réassemblage et contrôle SHA-256 | 2,23 | 2,73 |

Un passage local. Les deux dernières lignes sont un chronométrage
séparé sur les douze blocs, compteur de tokens inclus à la fragmentation.
161 tests ciblés et 5 362 tests de la suite locale complète réussis.
Empreintes des rapports de coûts Q, CV32E40P puis CVA6.

- `bc89857f57cf30e284e2e477df2a935f1d4a93320fc6da45e3e684bbba0fe6b3`
- `ff783089d462ea2001047ad6b33088b2ea7d991e1ec8e92a9bd46d7750f4ad44`

Le contrôle de la fidélité des messages est une condition préalable.
Il ne mesure ni les raisonnements ni les tokens de sortie. Préparer
H28 avec les témoins bruts et ciblés, les effets de présentation isolés
et une vérification d’abstention. Les résultats restent exploratoires.
Consulter les certifications sur [#577](https://github.com/Antoine310/scientist_parseur/pull/577),
[#578](https://github.com/Antoine310/scientist_parseur/pull/578) et
[#579](https://github.com/Antoine310/scientist_parseur/pull/579).
