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
