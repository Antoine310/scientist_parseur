# H24 · Que retrouve-t-on sans les fichiers RTL ?

## Contrat déclaré avant mesure

Base [#567 certifiée](https://github.com/Antoine310/scientist_parseur/pull/567#issuecomment-7874908105),
`a0ea87b9b000701a091e92db63087b723020f16e`. Reprendre sans modification
les deux configurations, les entrées, les clés et les limites de
[H22 et H23](h22-h23.md). Le [rapport SystemVerilog](h23-systemverilog.md)
sépare déjà les visites, les nœuds de syntaxe et les positions physiques.

**Question.** Quels champs un consommateur indépendant peut-il reconstruire
en disposant des seules représentations désignées ? Les fichiers originaux
restent autorisés au producteur, au constructeur de l'oracle et au correcteur.
Le lecteur ne reçoit ni les réponses attendues, ni un jeu de clés tiré du RTL,
ni le dépôt. Il restitue des valeurs explicites avant comparaison.

- Processus Linux neuf, sans imports du moteur, du frontal ou des oracles.
  Lire par tube après activation d'une liste fermée d'appels système.
  Vérifier les refus d'ouverture et de réseau dans le lecteur. Sans ces
  vérifications, ne publier aucun résultat autonome. Les empreintes des
  entrées et les références sont contrôlées dans le processus externe.
- A. Comparer les positions et textes par fichier et décalage d'octet,
  d'abord en utilisant la syntaxe #566 seule, puis avec les compléments
  physiques #567. Dénominateurs du lexeur H21, 69 273 et 452 547 tokens.
  Mesurer aussi la sorte du lexeur, la ligne et la colonne. Comparer les
  octets documentés à tous les octets source, espaces et commentaires inclus.
  Un décalage ne donne pas une ligne. Ne pas inventer le contenu des trous.
  Mesurer le recours explicite aux sources pour les champs non récupérés.
- B. Reconstruire les opérandes, opérateurs, contrôles, alternatives et
  actions des 428 occurrences always_comb de #565. Vérifier également
  les rattachements de #566, les déclarations englobantes, l'origine des
  macros et les compléments d'élaboration, notamment les conversions.
  Distinguer une information historique de #564, ce qu'apporte H23 seul
  et ce qui reste inconnu. Ne pas transformer un refus en fait positif.
- Comparer dans les deux sens. Signaler les réponses absentes, ambiguës,
  contradictoires ou supplémentaires. Tester les permutations, omissions,
  changements de contexte, confusions d'instances et corruptions après
  décodage, au-delà d'une vérification de fichier. Publier les contre-exemples.

Les résultats portent sur des vues stockées et ces lecteurs. Une variante
moins complète du lecteur peut donner une borne inférieure. Ni conclusion
d'exécution ou de valeur au cycle suivant, ni nouvelle preuve CPU, ni
mesure d'un agent IA. La réponse effectivement livrée relève de H25.

## A · Témoin physique avant lecture

Contrat 4db14fc. Le [correcteur de référence](../scripts/h24_lexical_reference.py)
relit les octets épinglés. Pour chaque fichier, il vérifie l'empreinte
historique de la suite ordonnée de tokens, sorte et coordonnées comprises.
Le frontal est le même qu'en H21. Il ne consulte aucune sortie H23.

- CV32E40P, 69 273 tokens, 628 770 octets.
  `cc3df258864d63c3be78ce4ff052aedcf62bc568a2f2b39e4dd41a1190863409`
- CVA6 RV64, 452 547 tokens, 3 423 755 octets.
  `066007f0474be9b97bc5789cd26be43f6452f94441d6360d197616b2dc260296`

Le lecteur A n'utilisera que la table des fichiers et des tokens de #566
puis les lignes brutes de #567. La sorte syntaxique peut différer de la
sorte brute. En cas de redécoupage d'un préfixe, s'abstenir sur la sorte.
Ne pas transmettre les ancres de #565 ou la réponse de référence.

### A · Résultats de la lecture isolée

Témoin 39e493c. [Isolation](../scripts/h24_isolation.py),
[lecteur autonome](../scripts/h24_lexical_reader.py),
[correcteur](../scripts/h24_lexical.py), [tests](../tests/test_h24_lexical.py).
Un interpréteur Python isolé, sans site, initialise les seuls modules
autorisés dans un répertoire temporaire, environnement vide et descripteurs
supplémentaires fermés. Le [filtre Linux existant](../scripts/rq3_probe.py)
bloque par défaut les appels système. Le processus vérifie le refus de lire un
fichier témoin et d'ouvrir une socket avant de recevoir les données par tube.
Le parent ne donne aucun chemin d'accès au dépôt ou aux corpus. Les noms
relatifs de la vue sont des données. Le code du lecteur est de confiance.
Cette isolation n'est pas une garantie pour un programme tiers arbitraire.

Une clé est un couple fichier et décalage d'octet. Plusieurs passages sur
un même début sont dédupliqués s'ils concordent. Les copies issues de macros
ne sont pas des débuts physiques supplémentaires. Avec #567, le lecteur
restitue les sous-tokens intérieurs et coupe le préfixe au premier fragment.
Il exige un recouvrement contigu du suffixe. Il ne fait aucune hypothèse de
sorte brute pour ce préfixe. Les textes, catégories et coordonnées sont
comparés séparément. Chaque mode s'exécute dans un nouveau processus.

| Champ exact en autonomie | CV32E40P #566 | Avec #567 | CVA6 RV64 #566 | Avec #567 |
|---|---:|---:|---:|---:|
| Positions attendues | 69 273 | 69 273 | 452 547 | 452 547 |
| Débuts restitués | 65 191 | 69 273 | 436 075 | 452 547 |
| Texte exact à la position | 65 133 | 69 273 | 434 561 | 452 547 |
| Sorte lexicale exacte | 65 043 | 69 067 | 435 321 | 450 345 |
| Ligne et colonne connues et exactes | 0 | 4 082 | 0 | 16 472 |
| Tous les champs exacts ensemble | 0 | 4 082 | 0 | 16 472 |
| Octets restitués et vérifiés | 257 583 | 275 434 | 1 740 002 | 1 777 316 |

Aucune clé en trop, aucun octet restitué différent. Avec les deux tables,
les 521 820 textes concordent à leur décalage, même quand les frontières
syntaxiques diffèrent des frontières brutes. Ce sont les unités du lexeur
de slang. Les deux modes peuvent conserver le même texte et annoncer
des catégories différentes de celles du lexeur avant prétraitement.

Les 1 572 préfixes ont une catégorie inconnue. Sur les 836 divergences
restantes de catégorie, le lecteur reprend IntegerLiteral alors que le
lexeur brut donne 563 Identifier, 243 Question et 30 RealLiteral. Ces écarts
restent visibles. Ils ne constituent pas une preuve d'erreur de valeur RTL.

**Contre-exemple de coordonnées.** Deux espaces suivis de x ou un saut
de ligne puis un espace suivi de x donnent le même texte au décalage 2.
La première entrée place x en ligne 1, colonne 3. La seconde le place
en ligne 2, colonne 2. Le test vérifie les deux avec le lexeur. Les
positions relatives de ces deux tables ne suffisent donc pas en général.
D'autres vues possèdent des coordonnées, en particulier #565. La solution
à examiner avant H25 est une table des débuts de ligne par fichier et des
exceptions de sorte, avec un coût de stockage à mesurer. Aucun gain présumé.

### A · Retour explicite au RTL

Le correcteur recharge séparément les fichiers épinglés, vérifie les
intervalles rendus, remplit les trous et relance le lexeur pour remplacer
uniquement les fiches incomplètes ou discordantes. Avec #566 et #567,
501 266 fiches nécessitent ce complément pour les cinq champs de ce lecteur.
Les 260 fichiers sont relus. Les 1 999 775 octets complémentaires, dont
espaces et commentaires, se distinguent des 2 052 750 octets des tokens.
La jonction est identique aux 4 052 525 octets d'origine et toutes les
fiches concordent après retour aux fichiers. Ce résultat assisté dépend
des sources. Aucun de ces octets ajoutés n'a obtenu de crédit autonome.

### A · Reproduction

Reprendre RAPPORTS, ROOT et STEM du [protocole H23](h22-h23.md).
Dans VUES, placer 566.json et 567.json de la même configuration.
Installer la bibliothèque système libseccomp sous Linux. Les tests de
lancement isolé sont conditionnels à sa présence. La mesure refuse
l'absence de filtre. Le témoin est également recalculé par le correcteur.

```sh
timeout 540 python -m scripts.h24_lexical_reference RAPPORTS ROOT STEM VUES ref.json
timeout 540 python -m scripts.h24_lexical RAPPORTS ROOT STEM VUES lexical.json
python -m pytest -q tests/test_h24_lexical.py tests/test_h2[1-3]*.py
```

69 tests locaux ciblés réussis. H24a n'affecte aucun analyseur historique.
Empreintes des rapports contenant, par fichier, les comptes, divergences,
empreintes des réponses et des clés de retour.

- CV32E40P `c5277202542189dbfdece291e60e1f0cf9152bdea51641d0eca0c585a5a8becf`
- CVA6 RV64 `f72dcfb45a11fb87c0b84733b3aa2b509ee1a85d0019bd8d9c006cc3a32a09ee`

## B · Contrat relationnel avant lecture

Base #568, 361bd8c. Préserver les données de H23 et les résultats négatifs
de A. Utiliser des requêtes indépendantes de la mesure de texte physique.
Les trois lectures ci-dessous n'emploient aucune source dans le processus
de réponse.

1. Lire les blocs de #565 sans la comparaison ni ses résultats. Restituer
   chaque écriture par instance et ordinal, les deux expressions, la position
   et le signe de l'opérateur, le processus et le chemin complet. Rendre
   les en-têtes et toutes les alternatives de case avec leur ordre. Rendre
   séparément les assertions et sorties de boucle avec leurs propres chemins.
   Le témoin ascendant de H23 et ses empreintes sont déjà figés.
2. Lire les nœuds, tokens, populations, liens et compléments de #566.
   Vérifier par instance et ordinal le rattachement de chaque visite à son
   nœud et la déclaration syntaxique englobante la plus proche. La définir
   comme le premier parent strict dont la sorte finit par Declaration.
   Contrôler le texte en tokens de cette déclaration, sans l'assimiler à la
   déclaration du symbole utilisé. Garder absences et détachements distincts.
   Confronter les identités implicites, références nommées et adresses de
   macro à des témoins externes. Préserver la multiplicité des expansions.
3. Sur toutes les connexions, conversions, sélections d'élément et de plage,
   mesurer les statuts historiques récupérables par les seuls compléments
   de #566 et la valeur des champs binaires de conversion. Relire séparément
   les statuts avec #564 et les conversions avec la vue positions d'origine.
   Dans les deux cas, confronter les réponses aux archives H21, sans prendre
   les résultats précédents comme requêtes. Distinguer une correspondance
   fixe, un refus conservé, une absence dans la projection et une divergence.

Les lecteurs ne recevront ni clés de correction ni empreintes attendues.
Figer avant le développement les témoins supplémentaires de relations et
de provenance. Une nouvelle élaboration sert au contrôle des références,
sans crédit d'exécution ou de résultat dynamique. Conserver les échecs,
ambiguïtés et écarts de populations même lorsqu'un autre mode réussit.

### B · Référence externe

Contrat 53f674c. [Témoin](../scripts/h24_relation_reference.py) obtenu
avant le lecteur. Le parcours ascendant des chemins vérifie de nouveau les
deux empreintes figées avant #565. Une élaboration supplémentaire numérote
les nœuds par visite du frontal, remonte depuis chaque visite élaborée
et relit la déclaration via son propre visiteur. Le témoin construit
séparément les positions d'expansion, les noms et les identités implicites.
Il partage le frontal et l'ordre du recensement avec les mesures antérieures.
Aucune des entrées 564 à 567 n'est lue pour produire ces réponses.

- CV32E40P, 24 instances, 882 déclarations parentes distinctes, aucune
  expansion non vide. `81975f15e8e584140b3134a036b3650463040dfd0664f201e86eae194205a0ca`
- CVA6 RV64, 404 instances, 3 630 déclarations parentes, 15 290 tokens
  de macro. `4f501e6ce8c6e452cb98a5c74346dfebfd88486dd6b0e0edca20223ffee4f89e`

Pour les quatre familles historiques, la référence est la table par clé
H21 #561 avec son empreinte inchangée et les champs positions des archives
déjà épinglées. La lecture autonome additionnelle de ces champs de positions
éprouve leur rattachement. Elle n'est pas une nouvelle validation de la
sémantique du producteur.

### B · Résultats autonomes

Témoin fd6ae44. [Lecteur](../scripts/h24_relation_reader.py),
[correcteur](../scripts/h24_relations.py) et
[tests adverses](../tests/test_h24_relations.py). Même isolation que pour A.
Chaque lecture se fait dans un processus neuf. Le lecteur de blocs recompose
les séquences à partir des intervalles et des indices de contrôle. Il renvoie
les textes et les listes de labels ordonnés. Seul le correcteur calcule
les empreintes de ces séquences pour le témoin ascendant, puis vérifie
l'égalité des deux listes canoniques, actions comprises.

| Population | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Écritures combinatoires concordantes | 2 328 / 2 328 | 5 692 / 5 692 |
| Dont sous au moins un contrôle syntaxique | 2 098 | 4 550 |
| Assertions immédiates avec chemin distinct | 0 | 240 |
| Sorties break avec chemin distinct | 0 | 5 |
| Visites des familles avec déclaration englobante | 16 536 / 23 145 | 189 047 / 273 155 |
| Visites hors familles avec déclaration englobante | 22 323 / 25 856 | 185 747 / 231 661 |
| Déclarations parentes distinctes relues | 882 | 3 630 |
| Visites des familles partageant leur cible syntaxique | 7 611 | 155 217 |
| Nœuds cibles de ce partage | 1 168 | 9 070 |
| Tokens de macro avec orthographe, origine et appel | 0 | 15 290 |

Le second lecteur propage la déclaration englobante en descendant l'arbre.
La comparaison comprend les niveaux, textes de déclarations, clés d'instance,
ordinaux, sortes, rôles, liens et identités, y compris les 51 implicites et
43 510 noms des visites supplémentaires. Les réponses coïncident avec le
témoin, absences incluses. 205 583 des 296 300 visites des familles ont
un lien direct et un contexte de déclaration. Les 6 981 détachements et
83 736 absences de nœud propre demeurent. Un contexte commun à plusieurs
instances ne suffit pas pour identifier une occurrence. Pour les visites
hors famille, conserver notamment les 5 509 sans lien ni complément de nom.

### B · Effet du choix des vues sur les réponses historiques

Première lecture par instance et ordinal sur les tables sites et supplement
de #566. Une correspondance explicite de bits porte des informations de
largeur, signe et domaine suivant la forme. Un refus ne reçoit aucun crédit
de correspondance fixe. La colonne H23 concerne strictement ce que ce
lecteur obtient des reçus complémentaires. Il n'essaie pas de recalculer la
sémantique du code. Un site lié au texte peut n'avoir aucun reçu de ce type.

| Statuts historiques récupérés | CV32E40P H23 | CVA6 RV64 H23 | Avec registre H22, deux cœurs |
|---|---:|---:|---:|
| Connexions | 370 / 782 | 1 795 / 4 108 | 4 890 / 4 890 |
| Conversions | 5 294 / 5 302 | 68 029 / 72 371 | 77 673 / 77 673 |
| Sélections d'élément | 39 / 1 834 | 4 731 / 31 194 | 33 028 / 33 028 |
| Sélections de plage | 0 / 820 | 0 / 5 461 | 6 281 / 6 281 |
| Total des quatre familles | 5 703 / 8 738 | 74 555 / 113 134 | 121 872 / 121 872 |
| Dont refus et non-résolutions restitués | 39 / 44 | 400 / 830 | 874 / 874 |

La seconde lecture prend les trois premiers champs d'identité du registre
#564 et son statut historique. Elle consulte aussi les lignes du rapport
positions pour les conversions. Les clés et les champs sont comparés
respectivement à H21 et aux positions archivées. Ce dernier contrôle mesure
la conservation des valeurs et le bon rattachement par le lecteur. Il ne
valide pas indépendamment le calcul d'origine.

Aucune réponse divergente sur ces champs, mais 41 614 statuts manquent
dans la première lecture, dont 435 résultats négatifs. Pour les conversions,
H23 restitue 73 323 fiches, dont 73 149 correspondances fixes et 174 refus.
Avec positions, les 77 673 fiches sont accessibles, dont 77 487 fixes et
186 refus. L'absence d'une correspondance ne doit jamais lever un refus.
Pour H25, tester explicitement l'accès au registre et aux reçus d'origine
même quand une expression a déjà un lien syntaxique.

### B · Reproduction

Dans VUES, placer les sorties historiques 561.json, 562.json, 564.json,
565.json et 566.json. Conserver les rapports natifs identifiés en H22.
Le lecteur n'accède pas au dossier. Le superviseur vérifie les empreintes.

```sh
timeout 540 python -m scripts.h24_relation_reference RAPPORTS ROOT STEM VUES ref-b.json
timeout 540 python -m scripts.h24_relations RAPPORTS ROOT STEM VUES relations.json
python -m pytest -q tests/test_h24*.py tests/test_h2[1-3]*.py
```

91 tests ciblés réussis. Les mutations incluent une permutation des
alternatives, un déplacement de branche d'action, deux instances de texte
identique, une confusion d'appel de macro, des différences de largeur et
de signe et une promotion indue de refus. Empreintes des rapports.

- CV32E40P `1903928c0491fab56a955d2aa8113df3e8d26fa5ce60a32c86ba653038a5c83c`
- CVA6 RV64 `bdedeb3162e73b44da1d2c3aed8630e2ec7c44d378cf46bb72239a38f51dc36a`

## C · Variante exploratoire de restitution des coordonnées

**Décision après A et B.** Les positions sans ligne ni colonne justifient
un complément mesuré séparément. Les sorties de #568 et #569, y compris
les divergences, ne changent pas. La variante C ne teste aucun transport
MCP. Elle reste dans H24. Les configurations de développement ont servi
au diagnostic. Cette variante ne vaut pas évaluation indépendante de la
généralisation.

**Avant essai.** Reprendre les empreintes des réponses brutes de A,
soit exactement 521 820 clés et cinq champs par clé. Geler trois lectures
en plus des deux mesures de A.

1. Même paire de tables avec une règle lexicale restreinte sur le texte
   des fragments de littéraux. Essayer de distinguer chiffres décimaux,
   points d'interrogation, identifiants et exposants décimaux lorsque le
   contexte du parseur a conduit à une étiquette IntegerLiteral. S'abstenir
   pour les formes non reconnues. Aucun nouvel octet de source en entrée.
2. Même paire, catégories de A inchangées, avec les longueurs physiques
   des lignes. Construire celles-ci sur les seuls octets épinglés, en amont
   dans le producteur. N'enregistrer ni contenu de lignes, ni décalages de
   tokens, ni catégories, ni étiquettes du correcteur. Dériver les
   coordonnées dans le lecteur. Vérifier les 20 554 coordonnées déjà
   explicites au lieu de les écraser.
3. Combiner les deux. Compter les réponses exactes par champ, les dossiers
   complets, les désaccords, les abstentions, le coût marginal de l'index
   en octets sérialisés et le besoin résiduel de source pour les champs
   et pour le fichier complet. Garder les deux dénominateurs distincts.

Référence déjà figée en 39e493c. Inclure des contre-exemples de longueurs
et d'appartenance, LF et CRLF, du texte multioctet et des cas hors du
sous-ensemble lexical. Vérifier que les fichiers aux mêmes longueurs
produisent les mêmes séries de nombres. Maintenir les limites du lexeur
brut. La mesure ne concerne ni les tokens d'un modèle ni la latence.

### C · Premier essai et conservation de l'index

Après eca1088, premier essai en mémoire. Les deux interventions combinées
rendent les cinq champs de toutes les fiches attendues sur les deux cœurs.
C'est une mesure exploratoire. Les longueurs des lignes occupent 46 522 et
240 811 octets en JSON canonique, en comptant l'enveloppe de chaque index.
Un test montre qu'une modification de frontière à taille totale constante
peut être invisible au lecteur si aucune coordonnée préexistante ne la
contraint. Conserver cette limite. Figer les deux index à l'extérieur du
lecteur et tester un décodage de fichiers indépendant du correcteur.

- CV32E40P `b674d0d4e9d779fa6059ed660d0abb48c34b293ba772eb1099df0f2f78bb5b4f`
- CVA6 RV64 `f7e299d9ac7883ec64e6815ec9b800cdb2413eab07d92bd662e962e38e396b8c`

### C · Résultats de l'index persisté

Le [producteur](../rtlprep/line_index.py) calcule la longueur en octets de
chaque ligne, terminateur compris. Il distingue LF, CR et CRLF. Le fichier
JSON comprend l'identifiant de configuration, le schéma et ces longueurs
dans l'ordre des fichiers. Le [lecteur](../scripts/h24_coordinate_reader.py)
cherche chaque décalage dans les cumuls de longueurs. Il vérifie les
coordonnées déjà fournies par #567. Un point déplacé sans témoin interne
peut passer ce contrôle local. Le lanceur exige donc aussi l'empreinte
externe de l'index fixé après le premier essai. Le test négatif reste présent.

**Exemple.** Pour `16'h1e20`, le contexte hexadécimal change la lecture
de `1e20`. Le lexeur hors contexte l'étiquette RealLiteral. La règle
restreinte retrouve cette étiquette par la forme de l'exposant. Elle ne
change ni le texte ni la valeur de l'entier SystemVerilog. Elle intervient
uniquement sur les fragments issus d'un littéral syntaxique entier, y
compris les préfixes redécoupés. Les autres catégories sont conservées.

| Lecture des deux configurations | Texte au décalage | Sorte brute | Ligne et colonne | Cinq champs ensemble |
|---|---:|---:|---:|---:|
| A, #566 | 499 694 | 500 364 | 0 | 0 |
| A, #566 et #567 | 521 820 | 519 412 | 20 554 | 20 554 |
| C, règle lexicale seule ajoutée | 521 820 | 521 820 | 20 554 | 20 554 |
| C, longueurs seules ajoutées | 521 820 | 519 412 | 521 820 | 519 412 |
| C, longueurs et règle | 521 820 | 521 820 | 521 820 | 521 820 |

Les cinq champs sont le décalage d'octet, le texte du token, la catégorie
du lexeur brut, la ligne et la colonne. L'identité de fichier et de
configuration est vérifiée séparément. 69 273 et 452 547 fiches complètes
sans aucune fiche ajoutée depuis le RTL dans le dernier mode. Cette
mesure ne prouve ni la fidélité sémantique du processeur ni la conservation
des commentaires. La règle répond à des observations sur ces deux corpus.
Un essai séparé avec CRLF, accents, fragments de nombres et
caractères de valeur inconnue n'est pas une validation externe sur un autre CPU.

**Coût de stockage.** L'index de 16 219 et 83 355 lignes physiques,
dernière ligne éventuellement vide comprise, ajoute 287 333 octets,
soit 7,09 % de la taille des fichiers RTL chargés. Les trois fichiers
JSON entiers de cette lecture, y compris les informations que la projection
n'utilise pas, atteignent 86 362 563 octets contre 4 052 525 octets de RTL.
Leur volume de stockage est nettement supérieur au RTL. La taille d'une
réponse ciblée, son coût en tokens LLM et son utilité restent à mesurer.
Le contrôle des fichiers entiers relit toujours les 1 999 775 octets
complémentaires de A, même lorsque toutes les fiches sont exactes. Les longueurs ne transportent pas le contenu des commentaires.

### C · Reproduction séparée

Dans un dossier VUES par configuration, placer uniquement 566.json et
567.json. Le [producteur de l'index](../scripts/h24_line_index.py) accède au
RTL. Pour le [décodage](../scripts/h24_readback.py), copier ces deux fichiers
et lines.json dans un dossier vide LECTURE. La commande de lecture ne prend
aucun chemin de source, de rapport natif ou de correction. Elle conserve le
filtre Linux et retourne les fiches explicites. Le [correcteur séparé](../scripts/h24_coordinates.py)
utilise le même témoin que A pour les trois variantes.

```sh
timeout 100 python -m scripts.h24_line_index ROOT STEM VUES
timeout 240 python -m scripts.h24_readback STEM LECTURE fiches.json
timeout 540 python -m scripts.h24_coordinates RAPPORTS ROOT STEM VUES coordonnees.json
python -m pytest -q tests/test_h24*.py tests/test_h2[1-3]*.py
```

[Tests](../tests/test_h24_coordinates.py). Empreintes des fiches produites
séparément avec les seuls trois fichiers de représentation. Chaque réponse
par fichier est comparée à celle de la mesure initiale.

- CV32E40P `88c44d4a4637458ca02e11d749d73d202d34eae4106a7caa500a4f4026933418`
- CVA6 RV64 `35e2481136dcc2a8f392e781f8b3a340ffed34a2c6312378f4dbed17c2e2f4b3`

Les deux rapports des variantes sont identiques octet par octet avant
et après persistance de l'index. 113 tests ciblés réussis. Suite locale
complète de 5 201 tests réussis sans omission avec les deux corpus
optionnels. Les vérifications GitHub et leurs rejeux sont consignés sur
les PR #568 à #570. Empreintes des rapports des trois variantes.

- CV32E40P `5c74738206a5e809b6bc5acb0d0f99802abe0dd0d3bb1b092284b7edcc5c7628`
- CVA6 RV64 `abd72a7b5023ef68f3145394bc5cc9d3658bcfb64d6a08f3a3a5f67b95413080`

## Passage à H25

L'unité suivante est le message effectivement remis à l'agent. Conserver
les budgets et mesurer les omissions après sélection, pagination et
troncature. Faire notamment porter le contrôle sur les 435 résultats
négatifs indisponibles dans la projection B restreinte et sur les
coordonnées que seule la variante C restitue intégralement ici. Préserver
les 5 509 visites hors famille décrites en H23 et les écarts de H21. La
généralisation du correctif lexical et les variantes hors configuration
restent ouvertes. Aucune inférence LLM ou fusion dans H24.
