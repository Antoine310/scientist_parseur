# Lots 6H à 6K — Périmètres et préparation des essais

## 6H — Oracle des identifiants

Reprendre sans déduplication les ordinaux #379 extérieurs à #394. Sur
RV64 le sondage relève 5800 paramètres d'itération (IdentifierName)
et 2509 paramètres avec Declarator. Les premiers ne constituent pas
5800 déclarations écrites. Pour chaque nom explicite, contrôler le
token physique entier et l'identité élaborée. Pour un accès membre
exiger aussi le token du champ de déclaration, le point et la résolution
en Field. Deux champs homonymes doivent rester distingués par leur
déclaration. Ni une valeur ni une équivalence de type ne s'en déduisent.

Exécuter scripts.check_rq_native_identifiers avec les manifestes, les deux
racines CV32E40P et CVA6, la référence #379 et une sortie neuve. L'archive
rtlprep-rq-native-identifiers conserve les ordinaux par instance. RV64
donne 25671 noms contrôlés dont 8368 couples accès et déclaration, 1806
absences de syntaxe, 113 champs sans nom physique ancré et 5800 paramètres
implicites. CV32E40P donne 2639 noms dont 42 couples, une absence de
syntaxe et 546 paramètres implicites. Un nom ne qualifie ni l'initialiseur
ni la largeur. L'instance racine n'a pas d'instanciation source.

## 6I — Oracle des itérations et autres familles

Le parcours des entrées des tableaux generate actifs, indépendant des
ordinaux de visite, donne 5800 entrées pour 818 boucles RV64 et 546
pour 28 boucles CV32E40P. Exiger une bijection entrée, bloc visité et
paramètre local implicite de même nom, avec égalité de la valeur signée
et de l'indice élaboré. Tester une boucle décroissante non unitaire.
Distinguer ce fait de structure de la correspondance des tokens #391
sur les corps generate, appels, boucles procédurales, concaténations,
répétitions et motifs d'affectation. Ne pas inférer les valeurs produites.

Exécuter scripts.check_rq_native_constructs comme #395 avec le dossier
#395 avant la sortie. rtlprep-rq-native-constructs conserve les deux
contrats séparés. Les 5800 et 546 paramètres implicites sont tous reliés
par identité et valeur. Les plages complètes concordent pour 15074/15174
visites RV64 et 1312/1312 CV32E40P. Le résidu RV64 contient 62 séquences
différentes, 30 tokens non physiques, six formes non admises et deux
absences de syntaxe. Un appel conserve le nom appelé et le texte du site,
sans preuve du corps ni des effets de la fonction.

## 6J — Oracle des événements issus de macros

Geler les refus #393. Le sondage RV64 donne 278 événements issus de
macros de registres et 140 processus correspondants. Contrôler dans
les tokens physiques le mot-clé, le nom de macro, le front, la position
du paramètre formel et l'argument explicite ou la définition de son
défaut simple. Exiger le nom de la déclaration élaborée. Une fixture
doit distinguer les deux chemins et refuser une substitution de front.
Séparer les assertions concurrentes des processus matériels. N'accorder
aucun crédit de corps complet au seul mot-clé de processus.

Exécuter scripts.check_rq_native_macro comme #395 avec les processus
#393 avant la sortie. rtlprep-rq-native-macro conserve les statuts
antérieurs. RV64 retrouve 34 arguments explicites et 244 par défaut.
Les 140 en-têtes always_ff restent partiels. Les 268 assertions ont une
séquence physique concordante (265 assert property, trois assume property).
Cela ne démontre ni leur activation ni leur satisfaction. Restent 21
processus RV64 et un CV32E40P sans récupération supplémentaire.
Slang fournit les origines après expansion. La lecture physique contrôle
les noms et positions, sans rejouer toutes les directives du préprocesseur.

## 6K — Règles de calcul fixées avant consolidation

Séparer les unités. Une famille forme une partition par statut. Pour
chaque statut, diviser son nombre de visites par celui de la famille,
arrondir à deux décimales au plus proche, demi vers le haut. Afficher
numérateur et dénominateur. Garder hors de tout score composite les
positions conditionnelles, les en-têtes seuls, les assertions et les
paramètres implicites. Vérifier la réconciliation des 48564 visites
RV64 et 4498 CV32E40P de #394 par ensemble d'ordinaux et les mutations
de population, de statut antérieur et de doublon.

Exécuter scripts.check_rq_native_baseline avec le parent des rapports
rq-native-{census,ledger,fidelity,identifiers,constructs,processes,macro}
et une sortie neuve. L'archive rtlprep-rq-native-baseline contient le
détail par statut et les empreintes des entrées. Les 27 familles de
CV32E40P et 29 de CVA6 RV64 ont un dénominateur dans la taxonomie #379.
Les constructions absentes de la taxonomie ne sont pas mesurées.

### Bilan par famille

Chaque cellule donne le nombre de correspondances du statut indiqué,
le nombre de visites et le pourcentage. Un tiret signifie famille absente
de l'inventaire de cette configuration. Le statut matched dépend de la
famille. Pour les noms, voir #395. Pour les plages, voir #391 à #393 et
#396. Pour les opérateurs, voir #389. Les liaisons et positions sont
celles de #387. Les événements issus de macros sont séparés des plages
directes. Une déclaration implicite ne s'ajoute pas à son itération.

| Famille et statut | CV32E40P | CVA6 RV64 |
| --- | ---: | ---: |
| `assignment` · `matched` | 3800/4169 (91,15 %) | 19644/21771 (90,23 %) |
| `assignment_pattern` · `matched` | 4/4 (100,00 %) | 213/216 (98,61 %) |
| `binary_operator` · `matched` | 4052/4052 (100,00 %) | 76426/76823 (99,48 %) |
| `call` · `matched` | 97/97 (100,00 %) | 2394/2396 (99,92 %) |
| `case` · `matched` | 128/132 (96,97 %) | 210/234 (89,74 %) |
| `concatenation` · `matched` | 351/351 (100,00 %) | 2349/2361 (99,49 %) |
| `conditional` · `matched` | 659/665 (99,10 %) | 2477/2625 (94,36 %) |
| `conditional_operator` · `matched` | 316/316 (100,00 %) | 3758/3919 (95,89 %) |
| `connection` · `direct` | 760/782 (97,19 %) | 3165/4108 (77,04 %) |
| `connection` · `equivalent_bits` | 0/782 (0,00 %) | 191/4108 (4,65 %) |
| `connection` · `fill` | 0/782 (0,00 %) | 55/4108 (1,34 %) |
| `connection` · `output_without_expression` | 5/782 (0,64 %) | 88/4108 (2,14 %) |
| `connection` · `slice` | 5/782 (0,64 %) | 499/4108 (12,15 %) |
| `conversion` · `fixed` | 5270/5302 (99,40 %) | 72217/72371 (99,79 %) |
| `element_select` · `conditional` | 17/1834 (0,93 %) | 2541/31194 (8,15 %) |
| `element_select` · `fixed` | 1707/1834 (93,08 %) | 27885/31194 (89,39 %) |
| `element_select` · `literal` | 110/1834 (6,00 %) | 204/31194 (0,65 %) |
| `generate_iteration` · `matched` | 546/546 (100,00 %) | 5767/5800 (99,43 %) |
| `generate_loop` · `matched` | 28/28 (100,00 %) | 798/818 (97,56 %) |
| `generate_scope` · `matched` | 233/233 (100,00 %) | 2323/2353 (98,73 %) |
| `genvar` · `matched` | 24/24 (100,00 %) | 654/654 (100,00 %) |
| `instance` · `matched` | 23/24 (95,83 %) | 403/404 (99,75 %) |
| `member_access` · `matched` | 42/42 (100,00 %) | 8368/10264 (81,53 %) |
| `net` · `matched` | 441/441 (100,00 %) | 3442/3442 (100,00 %) |
| `parameter` · `implicit_parameter` | 546/676 (80,77 %) | 5800/8309 (69,80 %) |
| `parameter` · `matched` | 130/676 (19,23 %) | 2509/8309 (30,20 %) |
| `port` · `matched` | 822/822 (100,00 %) | 4121/4121 (100,00 %) |
| `procedural_loop` · `matched` | — | 499/499 (100,00 %) |
| `process` · `assertion_span` | 0/127 (0,00 %) | 268/1162 (23,06 %) |
| `process` · `macro_header` | 0/127 (0,00 %) | 140/1162 (12,05 %) |
| `process` · `matched` | 126/127 (99,21 %) | 733/1162 (63,08 %) |
| `range_select` · `conditional` | 0/820 (0,00 %) | 139/5461 (2,55 %) |
| `range_select` · `fixed` | 820/820 (100,00 %) | 5320/5461 (97,42 %) |
| `replication` · `matched` | 53/53 (100,00 %) | 731/731 (100,00 %) |
| `signal_event` · `macro_default` | 0/120 (0,00 %) | 244/982 (24,85 %) |
| `signal_event` · `macro_explicit` | 0/120 (0,00 %) | 34/982 (3,46 %) |
| `signal_event` · `matched` | 120/120 (100,00 %) | 704/982 (71,69 %) |
| `subroutine` · `matched` | — | 29/29 (100,00 %) |
| `type_alias` · `matched` | 1/1 (100,00 %) | 38/38 (100,00 %) |
| `unary_operator` · `matched` | 328/328 (100,00 %) | 3803/3941 (96,50 %) |
| `variable` · `matched` | 1156/1156 (100,00 %) | 6107/6129 (99,64 %) |

### Avant les comparaisons LLM

1. **RQ1, périmètre des tâches.** Sélectionner des questions à prémisses
   vérifiables et des cas imposant l'abstention. Les 1896 accès membres
   RV64 non qualifiés, les 140 en-têtes seuls et les 21 processus sans
   plage complète sont des limites explicites. Distinguer assertions,
   activation réelle et comportement séquentiel. Tester la récupération
   hors opérateurs dans l'interface effectivement livrée.
2. **Indépendance.** Réserver des configurations et questions non utilisées
   au développement. Geler les réponses de référence, citations, critères
   de correction et jeu de contrôle négatif avant inférence.
3. **RQ2, ressources.** Comptabiliser construction, maintenance, acquisition
   du contexte, tokens, latence, mémoire, coûts et erreurs d'intégration.
4. **RQ3, comparaison appariée.** Même modèle, mêmes questions et budgets
   comparables avec RTL brut, index puis connaissances RTLPrep. Inclure
   modèles de pointe, intermédiaires et compacts suivant la directive
   révisée #304. Évaluer exactitude, justification, citations, abstention
   et extrapolations causales. Conserver les gains nuls ou négatifs.
   Aucune dépense ni campagne d'inférence engagée ici.
