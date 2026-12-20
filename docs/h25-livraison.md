# H25 · Conservation jusqu’au message

Point de départ [#570 certifiée](https://github.com/Antoine310/scientist_parseur/pull/570#issuecomment-7876900152)
à `f45d28cf2c500681161b79e310d6fbe4ab44d098`. Une information
reconstructible hors ligne peut encore disparaître dans la sélection,
la pagination ou le message fourni à un agent.

## Contrat préalable

Évaluer une sélection progressive explicite. Découvrir les clés, limiter
une requête à une instance ou un fichier, puis à une occurrence. Une
sélection différente doit rester accessible par une autre requête.
Distinguer ce qui est livré dès le premier message, ce qui requiert
une suite et ce qui est hors de la vue. Conserver l’identité de la
configuration, la provenance, la portée et les refus avec leur raison.
L’absence de résultat dans une sélection ne prouve aucune absence RTL.

| Étape | Sélection | Témoin externe au serveur |
|---|---|---|
| A · sites | Quatre familles H24b, instance et slot, filtre négatif | Inventaire H21, reçus de conversion des archives, défaut de la projection H23 |
| B · texte | Fichier, positions et lignes à la demande | Jetons physiques de H24, dont les positions complémentaires H23c |
| C · écritures | Écriture dans son processus avec gardes, alternatives et actions | Parcours natif H24b, dissocier syntaxe et effet |

Figer chaque correcteur avant la production. Égalité par clé et par
champ sur les deux configurations de développement. Rejeter omission,
ajout, duplication, mélange de configurations, modification et suite
incomplète. Le serveur expérimental en lecture seule reçoit une vue
préparée hors ligne et épinglée. Les témoins et le RTL sont réservés au
correcteur. Tester le SDK MCP réel sur stdio et lire exclusivement le
texte effectivement remis au client. Mesurer séparément le résultat MCP
resérialisé et le message outil canonique du client de référence, avec
un plafond par message de 4 096 octets, enveloppe incluse. Tester aussi
des budgets insuffisants. Aucun débit, coût en tokens ou comportement de
fournisseur ne se déduit de ces octets.

### A · Critères

Réconcilier les 121 872 visites H24b par configuration, instance et slot.
Mesurer séparément les 874 résultats négatifs et les 435 absents des
seuls compléments H23. Vérifier le détail des conversions lorsque le
reçu existe. Un lien syntaxique n’autorise jamais à supprimer le statut
historique ni à conclure à une exécution. Ne pas modifier le résultat
négatif H24b. Les autres familles restent hors de cette sélection.

### Limites durables

Conserver [H21](h21-conservation.md), [H22–23](h22-h23.md) et
[H24](h24-autonomie.md), notamment les 5 509 visites hors famille,
les 298 ascendances, les trois divergences et les deux refus du traceur.
Aucune extrapolation à tout SystemVerilog, aux configurations non
élaborées ou à la fidélité temporelle. Le choix automatique du meilleur
contexte selon la question reste une hypothèse O9. Aucune inférence.

La vérification initiale du témoin a trouvé des reçus de positions
au-delà des conversions. Inclure également les reçus de sélection
élémentaire et d’intervalle. La connexion conserve son statut sans
reçu de position. Les clés des 24 et 404 instances concernées et leurs
réponses attendues ont été figées avant le service.

| Configuration | SHA-256 canonique des groupes attendus |
|---|---|
| CV32E40P | `5090367c256913c820fa4f3f27f910359e516ed20d375f55598c55218d50abe9` |
| CVA6 RV64 | `7034b8629f1ef0ba08f013b15d59979c9f00a11dd141041811d01474530f90d1` |

## A · Résultats sur stdio

Le correcteur de 1ed9272 lit H21 et les positions de référence.
Le producteur joint séparément le catalogue H22 au recensement et
aux positions par instance et ordinal, même si le texte est déjà lié.
Les positions d’archive sont communes aux deux côtés. Le test porte
sur leur conservation, sans nouvelle preuve de la valeur calculée.

| Mesure | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Instances de la sélection | 24 | 404 |
| Sites des premières pages par instance | 362 | 5 542 |
| Sites exacts après pagination | 8 738 | 113 134 |
| Reçus de position joints | 7 956 | 109 026 |
| Messages par parcours des instances | 593 | 8 739 |
| Octets de ces messages | 2 321 087 | 34 066 437 |
| Négatifs en première page par instance avec filtre | 28/44 | 725/830 |
| Négatifs retrouvés par clé en un message chacun | 44/44 | 830/830 |
| Dont manquants dans la projection H23 de H24b | 5 | 430 |
| Octets de la vue préparée | 1 665 326 | 24 144 862 |

Les requêtes filtrées et individuelles recouvrent le même dénominateur.
Une clé exacte suppose qu’on l’a trouvée. Le répertoire des groupes
demande lui-même 1 et 16 messages. Le filtre livre les 874 résultats
en 437 messages, contre 874 demandes individuelles quand les clés sont
déjà connues. Il reste 121 résultats hors des premières pages filtrées.
L’objectif de sélection est de conserver la possibilité de les lire.

L’essai initial a refusé une page trop grande. Le calcul du curseur
oubliait l’échappement des guillemets. La version mesurée encode les
enveloppes, vérifie chaque taille finale, teste des limites rapprochées
et interdit toute acceptation d’un préfixe incomplet. Maximum observé
4 096 octets. Ce plafond porte sur le message du client, pas sur les
erreurs de protocole ou l’intégralité du transport JSON-RPC.

### Rejeu

Utiliser Python 3.11, le supplément `.[mcp]` épinglé, les deux racines
et les rapports décrits dans [H24](h24-autonomie.md). VUES contient les
entrées numérotées antérieures et le rapport H24b sous `569.json`.
Dans chaque commande, DESIGN vaut `cv32e40p` ou `cva6-rv64`. Utiliser
une destination neuve par exécution.

```sh
python -m scripts.h25_sites RAPPORTS RACINE DESIGN VUES SORTIE
```

Le client du SDK 2.3.0 lance un service optionnel séparé sur stdio dans
un répertoire temporaire. L’outil `rtl_context` accepte un groupe du
répertoire, une clé entière, un filtre négatif pour les sites et un curseur
lié à la vue, à la sélection et au budget. Chaque message contient un seul
texte JSON de données à traiter comme non fiables, inclus dans un message
`role=tool`, `tool_call_id=h25`. Sérialisation JSON ASCII canonique.
Le champ `stop` vaut `more`, `end` ou `budget`. En cas de budget insuffisant
refaire la requête depuis zéro avec un plafond adapté. Un curseur est un
contrôle de cohérence, sans authentification. Le serveur ne reçoit aucun
chemin à ouvrir du client et n’exécute aucun outil EDA. Ce montage ne
revendique pas le confinement système du lecteur autonome H24.

126 tests ciblés réussis. Empreintes des rapports H25a, dans l’ordre du tableau.

- `e87aef56fa1b985735deb9eaaca9892240f5bb7c25993d59613890fc2f0deba5`
- `a5543ca8dcf64f21399d15dd26b72bd374c78cfe4125f15f15256f8d50201f1b`

## B · Contrat de retour au texte

Après le head 5bbd34c. Une requête au fichier doit paginer les cinq champs
H24c de chacun des 521 820 tokens dans l’ordre physique. Une requête à
la ligne doit livrer tous les débuts de tokens de cette ligne, voisins
compris. Tester toutes les lignes touchées par les 20 554 positions H22
de masque 00. Joindre leurs témoins H23c de directive, macro et intérieur
de token. Une case vide indique seulement l’absence de ce complément.

Regrouper séparément les adresses physiques figurant dans
`disabledTokens` du frontal sur au moins une rencontre en configuration
figée. Vérifier la restitution des positions et lignes concernées sans
déduire l’activité de la seule présence du texte. Conserver les cas
sans correspondance et les répétitions d’inclusion. Ce témoin reste hors
du serveur. Aucune élaboration alternative ni qualification temporelle.

### Témoin B avant livraison

Sur les deux corpus, `scripts.h25_text_reference` combine la relecture du
lexeur et le témoin physique H23c avec un parcours des directives via
pyslang 12.1.0. Ce dernier mesure des rencontres de tokens physiques
explicitement désactivés dans une directive. Il trouve 3 980 et 1 300
rencontres directes non vides, soit 3 980 et 1 276 clés distinctes
(fichier, décalage, texte). Toutes sont appariées au masque 00. Les 14 et
20 éléments vides sont comptés à part. Les 24 répétitions CVA6 ne sont
pas des clés nouvelles. Vérifier les 558 et 2 475 lignes du masque,
dont 472 et 208 touchées par ces directives. Témoin et lecteur partagent
le frontal historique. Les empreintes incluent les clés du retour à la
ligne, les groupes attendus et les non-appariements.

- `90b262d9f7df256fb7f2178dfd474c9f13e27228235d67c1aaede2f58cbaed90`
- `3716ad5c950043c04fe4cb84ce3f4760a6f58eab8227fcab561d99aec9a40705`

### B · Résultats

Le client a parcouru le répertoire puis sélectionné un fichier à la fois
et, séparément, les lignes du témoin 57474fc. `group` désigne le fichier
du répertoire et `key` la ligne à partir de 1. Chaque résultat mentionne
une portée physique avec activité inconnue. Le producteur relit les vues
de H24c en isolation et rattache les témoins de H23c. Les réponses sont
comparées par fichier, ordre, décalage d’octet, texte, catégorie, ligne,
colonne et provenance supplémentaire éventuelle.

| Mesure | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Fichiers | 28 | 232 |
| Tokens des premières pages par fichier | 2 110 | 17 749 |
| Tokens après pagination des fichiers | 69 273 | 452 547 |
| Messages du parcours des fichiers | 992 | 6 301 |
| Octets des messages de ce parcours | 4 007 428 | 25 276 502 |
| Lignes complètes en une réponse | 548/558 | 2 399/2 475 |
| Messages pour les retours à la ligne | 568 | 2 551 |
| Tokens reçus sur ces lignes, voisins compris | 4 436 | 37 116 |
| Témoins du masque 00 présents sur ces lignes | 4 082 | 16 472 |
| Octets de la vue préparée | 2 982 944 | 18 625 235 |

Les 86 lignes incomplètes au premier message exigent une suite. Tous les
champs contrôlés concordent après pagination. Les 5 256 positions écartées
au moins une fois sont dans les réponses. L’étiquette de désactivation
provient exclusivement du témoin externe, le service ne la produit pas.
Ces mesures n’incluent ni un texte original octet par octet, ni le choix
autonome de la bonne ligne par un modèle. Les populations se recouvrent.

134 tests ciblés réussis. Rejeu avec les entrées H24c de la même
configuration, y compris `lines.json`. Le script du témoin seul est
`scripts.h25_text_reference`, avec les mêmes arguments.

```sh
python -m scripts.h25_text RAPPORTS RACINE DESIGN VUES SORTIE
```

- `c65dbb6ed1ed4836c87e1d2d16b56917305fea00496d068880d9764731b13c56`
- `9b6f2b8bb56e2703919f0f3b3459b8c43afe58f82744e82eb1f698967f585c80`

## C · Contrat de sélection des écritures

Après b20ade4. Distinguer trois demandes successives.

1. Trouver les écritures dans une instance. L’index doit indiquer le
   processus, le fichier, les positions, l’opérateur, le statut du
   compilateur historique avec le premier motif de refus et le nombre
   de contrôles et d’actions. Signaler que le détail manque encore.
2. Sélectionner une écriture. Livrer les opérandes, en-têtes, branches
   et alternatives dans l’ordre, et les actions du processus avec leur
   chemin. Conserver l’ancre et les limites pendant toute la pagination.
   Mesurer les réponses partielles. Exiger les 8 020 demandes distinctes
   et les 428 processus avant de conclure sur ce périmètre. Comparer les
   actions pour chaque demande, puis les compter une fois par processus.
3. Depuis les coordonnées reçues, relire par MCP la ligne physique de
   chaque opérateur, en mutualisant les lignes identiques. Mesurer les
   correspondances au même début et avec le même texte brut. Documenter
   séparément les écarts éventuels de découpage ou de prétraitement.

Le témoin lit le statut historique H21, remonte les parents via le
parcours natif H23/H24 et vérifie les lignes du lexeur H24. Mesurer les
adresses autonomes et le retour au texte séparément. La cible de ce test
est la transmission d’un contexte syntaxique. Une condition n’établit
ni sa satisfaction ni un ordre de priorité effectif. Conserver les refus
historiques même lorsque la syntaxe est entièrement disponible.

### Témoin C avant livraison

Sur le contrat ecf64bb, le témoin natif confirme 2 328 et 5 692 écritures.
Les clés des lignes attendues sont au nombre de 2 328 et 4 128. Un
opérateur peut être rencontré dans plusieurs instances. Le compilateur
historique de H21 refuse 48 et 357 processus auxquels sont rattachées
2 258 et 5 671 écritures. Il s’agit du statut du processus entier au
moment de H21. Aucune conclusion sur la faisabilité de chaque écriture
prise isolément ou sur les règles futures. Les empreintes incluent les
résultats du retour au texte attendus, indépendamment du lecteur H23.

- `dcd08dbefc0f86cbf02b3a8762b50cea7c26319ffd77ad10573283cc6fcb776a`
- `381f455e813ffc8235f200340beb29c9813dd155a7a5809a4837ed6a57c25bdc`

### Utilisation locale à la demande

Les trois vues sont préparées séparément. Le service reste optionnel et
ne remplace pas le serveur historique. Depuis un environnement de
reproduction H24, avec les vues numérotées et les archives de la même
configuration, préparer uniquement la vue nécessaire. Exemple pour
CV32E40P, chemins de sortie neufs.

```sh
python -m scripts.h25_prepare sites cv32e40p VUES sites.json --reports RAPPORTS
python -m scripts.h25_prepare writes cv32e40p VUES writes.json
python -m scripts.h25_prepare text cv32e40p VUES text.json
python -m rtlprep.context_mcp writes.json SHA256_DE_WRITES
```

Chaque préparation imprime le SHA-256 du fichier correspondant. Le
vérifier avec les mesures avant de le donner au processus stdio lancé
par le client. Une vue par processus. Dans chaque réponse, contrôler
`configuration_id`, `population_sha256`, `snapshot`, le groupe et la clé.
Vérifier la continuité des pages avant d’utiliser leur contenu. Un appel
sans argument à `rtl_context` renvoie le répertoire de la vue. Exemple
d’une navigation sur la vue des écritures de cette configuration.

```json
{"group":"cv32e40p_core.cs_registers_i"}
```

L’index suffit pour repérer les écritures. Il indique notamment un
premier refus historique pour le processus 312. Choisir ensuite une
écriture et demander son détail par son ordinal dans cette instance.

```json
{"group":"cv32e40p_core.cs_registers_i","key":313}
```

Chaque page porte la même ancre avec le fichier, le processus, le statut,
le nombre de gardes et d’actions. Les alternatives d’un case sont groupées
sans couper un libellé. Une unité trop grosse pour le budget laisse
un résultat incomplet. Les sections se lisent dans l’ordre, affectation,
contrôles et alternatives, puis actions de processus avec leurs propres
contrôles. Pour retrouver le texte dans la vue physique, reprendre
`anchor.file` comme groupe et la ligne de `anchor.operator_at` comme clé.
Comparer les deux identités de configuration et population. Les empreintes
des vues, elles, diffèrent. Aucune sélection automatique par thème,
aucune inférence de comportement matériel à partir de la seule navigation.

### C · Résultats

| Mesure | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Instances de la vue des écritures | 16 | 232 |
| Processus always_comb | 66 | 362 |
| Dont refusés par le compilateur historique H21 | 48 | 357 |
| Écritures de l’index | 2 328 | 5 692 |
| Dont avec un chemin de contrôle | 2 098 | 4 550 |
| Détails complets dès le premier message par clé | 2 114 | 4 754 |
| Détails exigeant une suite | 214 | 938 |
| Messages du parcours de l’index | 81 | 348 |
| Messages de détail | 2 564 | 8 373 |
| Octets de ces messages de détail | 5 932 996 | 19 879 324 |
| Écritures exactes après pagination | 2 328 | 5 692 |
| Lignes physiques distinctes relues | 2 328 | 4 128 |
| Opérateurs au même début avec le même texte | 2 328 | 5 692 |
| Octets de la vue préparée | 3 268 201 | 10 694 817 |

Le premier message de détail est complet pour **6 868/8 020 écritures
(85,64 %)**, une fois la clé connue. Les 1 152 autres ont toutes un chemin
de contrôle et 408 incluent aussi des actions. Pour ces 1 152 demandes,
s’arrêter à la première page aurait livré un contexte partiel.
La consultation intégrale retrouve les opérandes, chemins et actions
comparés au témoin ee9c961. Le client a comparé les actions répétées
dans chaque processus avant de compter une seule fois les 240 assertions
immédiates et 5 interruptions de boucle. Leur présence ne dit rien
de leur déclenchement. La ligne des opérateurs a été consultée à partir
des réponses effectives. Toutes les lignes de ce parcours particulier
tiennent dans un message chacune.

Les résultats portent sur le code fcd160f. Rejouer le témoin seul avec
`scripts.h25_control_reference` et les mêmes arguments. Les vues de H24c
et les sorties antérieures 562, 564 et 565 sont nécessaires.

```sh
python -m scripts.h25_controls RAPPORTS RACINE DESIGN VUES SORTIE
python -m pytest -q tests/test_h2[1-5]*.py
python -m pytest -q
```

- `15e115b7e525986f52935ff9ee4f82c5ec1723176385cde940b19773e086a12d`
- `8829efc360769b35c8926be1cd5f1389715e4cdc238c51c221251405641d9cd3`

## Bilan de la livraison

Au total, 19 753 sélections et 38 908 messages outil pour **un parcours
de contrôle** de A, B et C sur les deux cœurs. Il s’agit d’un parcours
exhaustif des sélections annoncées et de retours ciblés qui se recouvrent.
Ces 105 603 400 octets n’estiment pas le budget pour répondre à une
question. Le protocole ne mesure ni les requêtes entrantes, ni la
fenêtre de contexte d’un modèle, ni son aptitude à choisir les bonnes
clés ou à suivre les curseurs. Les mesures de la première page sont
conditionnelles à la sélection. Elles ne s’additionnent pas entre vues.

L’activation explicite dissocie découverte, détail et citation. L’idée
d’un choix automatique à partir de la question reste à tester à qualité
égale avec les mêmes sources. Le coût de construction et des parcours,
les cas où il faut le RTL original et les éventuels surcoûts devront
rester visibles. Les processus refusés ne deviennent pas des règles par
la seule livraison du texte. La suite H26 est une qualification distincte.

### Empreintes des vues préparées

| Vue | Configuration | SHA-256 |
|---|---|---|
| sites | cv32e40p | `726807aa2c40d30ec6a6ae08fd110c8a81583f5486e1a001d265d021025ddfd0` |
| text | cv32e40p | `b6907960e2ea4dfd6cc1574532df91692e6adf4387f82d602ef718e03f058f31` |
| writes | cv32e40p | `adf1933798ae421df53a23b84143844f9621bbd3cb47d2dd74f75fd83d4a2c68` |
| sites | cva6-rv64 | `a2071675073e821cdb8fb35ab3d815cc2048aa19b10e4366287a4f3b3ae8a23e` |
| text | cva6-rv64 | `493636b03941dc48fe55c90c100cade6aba55f966b0b6a1da4bf702cbbc13fc9` |
| writes | cva6-rv64 | `3e25d3e7f9cba189cbd60d0fdef0607eb2c08851be619ac0758a5cf305a7753e` |

Les six préparations en ligne de commande et l’exemple de sélection du
slot 313 ont été exécutés localement. Les empreintes concordent. Les
quatre rapports A et B ont été reproduits octet pour octet avec le code
de C, en complément des 144 tests ciblés et des 5 232 tests de la suite
complète réussis. Aucun nouveau banc de simulation ou de preuve requis
pour ces contrats de transport. Les CI des PR et les contrôles de leurs
archives font l’objet de certifications séparées.
