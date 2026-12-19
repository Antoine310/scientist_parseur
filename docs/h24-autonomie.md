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
