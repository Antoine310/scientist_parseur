# Projection expérimentale d’une instance

Installer l’option `hierarchy` puis exécuter
`python -m rtlprep.effects_v2 examples/counter/design.json --out reports/vue`
dans un répertoire de sortie neuf. `--instance top.dut` sélectionne un chemin
actif. Les options `--no-fold` et `--no-alias` désactivent la sélection
des branches et les abréviations. L’index et le graphe existants restent indépendants.

`project(compilation, instance)` lit l’AST élaboré par Slang. Le codec de tokens
et l’arbre de contrôle viennent du prototype RTLPrep fourni avec l’expérience.
`effects.txt` porte la vue et sa légende. Les ports scalaires ont un bit.
Les bornes multiples suivent l’ordre déclaré. Dans une structure, les positions
sont relatives au membre englobant, zéro désigne le poids faible. Une largeur
entre crochets sur un port simple donne le nombre de bits. CFG donne les
valeurs effectives, y compris les surcharges des paramètres du corps.
`shapes=False` permet de mesurer le coût de ce contexte.

`decode(texte)` rend uniquement le corps SV. La reconstruction complète
(`replay.sv`) suppose la même enveloppe, les mêmes paramètres, paquets,
types et dépendances. Les alias LET portent sur des tokens entiers.
Le décodeur ne consulte ni l’AST d’origine ni `audit.json`. Ce dernier
donne les empreintes, les sites source, les choix, les ports et les
séquences d’écritures. Chaque processus garde son ordre SV local. Les
gardes inconnues et les sites ayant plusieurs spécialisations restent explicites.

Les ports d’interface, les macros développées dans la cible, les identifiants
échappés et les directives qui changent le contexte peuvent provoquer un refus.
Un corps enfant externe ou une configuration partiellement résolue demande
encore son contexte. L’égalité des tokens après décodage vérifie le codec
sur le corps spécialisé. Elle ne démontre ni l’équivalence de la spécialisation,
ni le comportement temporel. Les simulations binaires ont une couverture finie.

## Propagation typée

`propagate=False` conserve les expressions. Chaque écriture de l’AST retenue
dans `writes` décrit la cible, les conversions, les largeurs et le signe.
Un décalage logique constant suivi d’une troncature devient une sélection
si tous les bits proviennent du vecteur non signé. Un décalage qui ferait
entrer des zéros, un cast explicite, un appel ou un décalage arithmétique
conserve sa syntaxe. Un multiplexeur à deux bras non signés de même
largeur peut être tronqué sur chaque bras, y compris pour un sélecteur X.
Les constantes uniformes sont écrites dans le contexte de la destination.

Un corps entièrement constitué de copies parallèles de tranches entre
ports plats peut devenir une boucle generate. Toutes les positions, les
pas et les tailles doivent correspondre sur au moins trois répétitions.
Le contrôle conserve les sites originaux et l’audit marque cette substitution.
Une rupture de pas laisse les affectations séparées.

## État suivant

`state_updates` sépare les processus, leurs événements et les écritures
dans l’ordre source. Les mises à jour différées lisent les valeurs disponibles
à l’exécution de l’instruction. Chaque bras de if garde son identité, y compris
le bras sinon en présence de X. Une instruction opaque, une boucle ou un appel
reste dans le contrôle. Cet inventaire ne conclut jamais au maintien sur un
chemin incomplet. `state=False` désactive la présentation de l’état compact.

Pour une chaîne de décalage d’un seul processus, la vue peut indiquer le
premier front où l’entrée peut atteindre une autre équation par le bit 0.
Il faut rester dans le même bras, avec des entrées stables et la logique
combinatoire établie avant chaque front. Une garde supplémentaire, une
réécriture, un deuxième processus ou une écriture bloquante empêche ce calcul.
Le fil de calcul reste physiquement présent au décodage.

Les variables privées peuvent recevoir un nom court lorsque déclaration et
références sont locales. Le rapport donne la correspondance `private_names`.
Les ports conservent leurs noms. Les sondes externes hors compilation et
l’accès aux variables internes par VPI sont hors périmètre. Désactiver les
alias pour conserver les noms locaux.

## Transferts et notation SV2

`transfers=False` désactive le groupement et la présentation compacte.
Des copies non bloquantes voisines, dans le même bloc séquentiel, deviennent
un transfert par concaténation. Chaque champ a la même largeur des deux
côtés et sa destination est distincte. Un reset tardif reste une écriture
séparée. Les suppressions de stockage demandent une variable privée,
une déclaration simple, des écritures pures de la variable entière et
aucune lecture restante. Les décisions figurent dans l’audit. Les constantes
de type entier signé de 32 bits peuvent devenir des littéraux de même type.
La sélection de generate exige une seule branche active pour tous les sites.

- Les listes IN et OUT incluent les correspondances `abréviation=port`.
  Un port peut être décrit au premier emploi par `in[8].a` ou `out b[8]=a;`.
  Le second cas est une liaison continue. `out bus_{…}` applique le préfixe
  à chaque champ. `like` reprend la disposition d’un autre port.
- `ports` restitue des déclarations non ANSI dans l’ordre indiqué.
  Les entrées et sorties sont des fils sauf mention `reg`.
- `reg [8]Q=0,N F` représente deux registres sur huit bits Q et N,
  suivis d’un bit F. Seul Q est initialisé. Les espaces séparent les
  déclarations. Les virgules conservent le type et la largeur du groupe.
- `@+c,-r` déclenche le processus au front montant de c ou descendant de r.
  Le préfixe ff conserve always_ff. `comb` conserve always_comb.
  `→` introduit une affectation continue. Le deux-points ouvre un bloc
  indenté ou le reste de la ligne. Les opérateurs = et <= gardent leur sens SV.
  L’expansion du texte doit redonner tous les tokens du corps transformé.

## Gardes, priorités et dépendances

Une définition visible telle que `§1=F=1;U=1;` est développée à chaque
occurrence de `§1;` dans le même ordre. Le texte partage des séquences
contiguës ou une condition identique sans en mutualiser l’exécution.
La substitution est retenue si son économie estimée couvre la définition.
Un opérande gauche neutre prouvé constant peut disparaître en contexte
de test booléen. La transmission d’un signal de valeur Z à travers une
expression logique reste distincte d’une simple copie. Désactiver cette
passe avec `guards=False`.

Chaque section DEPENDENCY montre une instance active, son raccordement
et la projection de son corps avec ses propres alias et événements.
Le budget inclut toutes les sections. Les déclarations des paramètres du
corps restent visibles avec leurs défauts. La ligne CFG indique la valeur
prioritaire à l’exécution. Le rejeu du corps parent utilise le module
enfant externe fourni par le design. Il garde l’instanciation explicite.
`dependencies=False` conserve uniquement la frontière externe. Les
cas non projetables sont signalés, l’exploration est bornée à 128 instances
et 16 niveaux sous la cible. Une connexion non résolue est marquée `?`.

## Demandes et copies au front

La notation `A⇒{H,L}<={h,l};` joint une demande combinatoire à son
transfert. Une demande vaut zéro par défaut. La ligne `take A else B,C`
dans un processus d’horloge consomme A ou, à défaut, B, puis examine C
indépendamment. Les données sont lues au front. Une remise à zéro plus
tardive conserve sa position. Le décodeur reconstruit deux processus,
les indicateurs privés et chaque garde. Cette notation exige quatre sites
par indicateur scalaire privé (déclaration, défaut, activation, lecture),
des copies de mots et un ordre de déclaration vérifiable. Une lecture
supplémentaire maintient les processus séparés.

Les préfixes des familles de ports peuvent aussi être communs dans IN et
OUT. Ainsi `bus_{d=data[8] ready}` indique les ports bus_data et bus_ready
avec l’alias d pour le premier. Un groupe `reg(0)` initialise les registres
à zéro sauf mention `=X`, qui garde une déclaration sans initialiseur.
`A,B<=0` exprime deux écritures successives dans cet ordre. Les déclarations
et écritures sont vérifiées par redécodage. Une collision de notation
déclenche un retour au corps explicite, consigné dans les décisions.
L’option `transitions=False` permet de mesurer ces regroupements.
Les bornes et répétitions entières constantes demandent une valeur
commune aux occurrences du site et un entier signé de 32 bits pour
remplacer directement un indice.

## Tables de transition et recherches

Une ligne telle que `@+c Q(init=0)<=if(r) 0 else if(en) D;` réunit
l’initialisation et la mise à jour différée au front montant. Le cas
sans écriture conserve le comportement de la branche SV vide.
`case{A,B}` compare exactement la concaténation, y compris si un bit
est inconnu. `default:hold` conserve le bloc vide. Le regroupement
demande une initialisation suivie du processus correspondant, des
destinations identiques, un reset synchrone et des bras simples.
Les cas à masque, écritures partielles et événements multiples restent explicites.

`each i=0..<N` développe des copies parallèles pour les indices de zéro
à N exclu. Dans `out[64] y[8*i+:8]`, 64 est la largeur totale du port.
`last uint i=0..<N Q if M[i]` garde dans Q le dernier indice accepté
par le test SV de M[i]. Sans correspondance, la valeur précédente subsiste.
Les destinations d’une telle recherche sont distinctes et ne pilotent
aucun des masques lus dans la boucle. `scope` conserve le bloc generate
actif avec son nom. `rules=False` permet de désactiver ces notations.

Les dimensions constantes des mémoires rectangulaires conservent leur
sens et leurs bornes. Une copie de tranche vers une sonde privée sans
lecteur peut disparaître. Le rapport en garde la trace. La mention
`IN from parent pins` reprend les entrées effectivement raccordées, avec
noms, types et alias identiques, pour une feuille directement sous la cible.
Le rapport distingue alors l’empreinte de la vue autonome de l’enfant
et celle de la section incluse.

## Sensibilité et échantillonnage

Dans les processus à sensibilité implicite, une écriture privée sans
lecteur est conservée si elle lit un identifiant. Sa suppression pourrait
changer le déclenchement du processus. Cette précaution vise la passe
de suppression de stockage. Elle ne constitue pas une preuve sur les
delta-cycles, les courses ou les changements de sensibilité induits par
la spécialisation des branches. La borne temporelle d’une chaîne avec
reset asynchrone demande un unique front descendant qui corresponde
au test de reset actif bas.

Une concaténation constante non signée à deux états peut se lire comme
un littéral décimal de même largeur. Les valeurs inconnues restent en SV.
Dans une famille, une sortie reliée directement peut porter son alias,
comme `out ready(r)=V;`. Deux listes de même taille, comme `A,B<=C,D;`,
expriment la copie positionnelle par concaténation. La notation du
port s’applique aussi aux groupes préfixés. `sampling=False` permet
de mesurer ces présentations. Les alias des entrées héritées sont
répétés dans la section de l’enfant pour en permettre le décodage isolé.

## Configuration structurée et reset asynchrone

Une structure de configuration trop large pour être rendue comme entier
peut être couverte par ses seuls champs utilisés. Chaque accès restant
doit sélectionner directement un champ entier simple dont la valeur
élaborée est commune à toutes les occurrences. Le paramètre reste marqué
EXTERNAL dans les autres cas, notamment pour une lecture du mot entier,
une sous-sélection ou un champ non résolu. CFG peut donner la valeur
d’un alias défini dans LET. Les types et paquets du design restent requis
pour élaborer le corps décodé.

Dans `@+c,async(!r): Q<=0;` la branche de reset est évaluée sur les
événements du processus, front montant de c ou descendant de r. Le bras
`else` s’applique quand le test du reset échoue. La notation conserve
l’ordre des événements et l’opérateur de test. Elle demande deux entrées
scalaires, la même entrée pour le front descendant et le test actif bas,
ainsi qu’une branche de remise à une valeur constante. Une flèche dans
`logic T←a|b;` relie la déclaration à son affectation continue adjacente.
Elle n’initialise pas T. `context=False` désactive ces présentations.
