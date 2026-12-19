# Que conserve RTLPrep du SystemVerilog après H23 ?

## Résultat pour la thèse

La nouvelle représentation conserve les arbres de syntaxe observés après
prétraitement dans deux configurations. Elle relie les occurrences élaborées
à ces arbres et distingue les informations ajoutées par l'élaboration.
Sur ces deux configurations, les **8 020 écritures dans les 428 always_comb**
sont accessibles avec leurs opérandes et leur ascendance syntaxique. La
qualification de l'exécution, des priorités et des valeurs reste plus étroite.
Il n'existe pas de pourcentage démontré de couverture de SystemVerilog.

**Exemple.** Pour `y |= b` dans une boucle avec un `break` conditionnel,
la vue combinatoire rend `y`, `|=`, `b`, l'en-tête de boucle et le chemin
du break. Le frontal crée en plus une opération binaire pour la lecture et
la modification de la cible. La vue générale rattache cette opération à
l'écriture. Ces faits ne suffisent pas à décider quelle itération est exécutée
ou quelle valeur de `y` est finalement observée.

[Protocole, empreintes et rejeu](h22-h23.md) · [Mesures d'origine](h21-conservation.md)
· [Suite du programme](roadmap-objectifs-8-9.md).

## Ce qui a été mesuré

Les sources sont celles du [CV32E40P](rq1-lot4-373.md) et de
[CVA6 RV64](cva6-core-filelist-import.md) figés. Une définition réutilisée
peut avoir un seul intervalle de texte et plusieurs occurrences élaborées.
Inversement, plusieurs nœuds élaborés peuvent résulter d'un seul opérateur.
Les populations suivantes ne s'additionnent pas.

| Unité | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Fichiers physiques de la configuration | 28 | 232 |
| Instances actives | 24 | 404 |
| Nœuds de syntaxe avec intervalle contrôlé | 51 295 | 377 699 |
| Sortes syntaxiques observées | 113 | 200 |
| Tokens directement physiques dans la syntaxe | 65 191 | 436 075 |
| Tokens issus de macros dans la syntaxe | 0 | 15 290 |
| Marqueurs vides de la syntaxe | 302 | 2 905 |
| Occurrences de familles historiques | 23 145 | 273 155 |
| Avec lien direct vers la syntaxe | 16 536 | 189 047 |
| Avec reçu alternatif sélectionné, refus compris | 6 608 | 84 058 |
| Avec identité élaborée complémentaire seule | 1 | 50 |

Les trois dernières lignes partitionnent chaque population historique.
Un reçu peut être un diagnostic explicite. Le nombre de fiches ne quantifie
pas la fidélité sémantique. Les 201 sortes de syntaxe distinctes sur l'union
sont des catégories du frontal, sans correspondance univoque avec les
règles de grammaire de la norme.

### Liens directs par famille

Chaque fraction indique le nombre d'occurrences rattachées à un nœud de
la forêt partagée sur le nombre d'occurrences élaborées de cette famille.
Un tiret indique qu'aucune occurrence n'a été recensée dans la configuration.
Le lien désigne la syntaxe que slang associe à l'objet. Il ne garantit
pas que le fragment inclut les définitions de types, la portée englobante
ou toutes les dépendances nécessaires pour répondre à une question.

| Famille | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| `assignment` | 3 811 / 4 169 | 20 485 / 21 771 |
| `assignment_pattern` | 4 / 4 | 216 / 216 |
| `binary_operator` | 4 052 / 4 052 | 76 798 / 76 823 |
| `call` | 97 / 97 | 2 394 / 2 396 |
| `case` | 132 / 132 | 234 / 234 |
| `concatenation` | 351 / 351 | 2 361 / 2 361 |
| `conditional` | 665 / 665 | 2 625 / 2 625 |
| `conditional_operator` | 316 / 316 | 3 919 / 3 919 |
| `connection` | 412 / 782 | 2 313 / 4 108 |
| `conversion` | 8 / 5 302 | 4 342 / 72 371 |
| `element_select` | 1 795 / 1 834 | 26 463 / 31 194 |
| `generate_iteration` | 546 / 546 | 5 800 / 5 800 |
| `generate_loop` | 28 / 28 | 818 / 818 |
| `generate_scope` | 233 / 233 | 2 353 / 2 353 |
| `genvar` | 23 / 24 | 20 / 654 |
| `instance` | 23 / 24 | 403 / 404 |
| `member_access` | 42 / 42 | 8 481 / 10 264 |
| `net` | 441 / 441 | 3 442 / 3 442 |
| `parameter` | 130 / 676 | 2 509 / 8 309 |
| `port` | 822 / 822 | 4 121 / 4 121 |
| `procedural_loop` | — | 499 / 499 |
| `process` | 127 / 127 | 1 162 / 1 162 |
| `range_select` | 820 / 820 | 5 461 / 5 461 |
| `replication` | 53 / 53 | 731 / 731 |
| `signal_event` | 120 / 120 | 982 / 982 |
| `subroutine` | — | 29 / 29 |
| `type_alias` | 1 / 1 | 38 / 38 |
| `unary_operator` | 328 / 328 | 3 941 / 3 941 |
| `variable` | 1 156 / 1 156 | 6 107 / 6 129 |

### Ce que cachent les fractions faibles

- **Conversions.** Une extension implicite peut n'avoir aucun texte dédié.
  Sur les 5 294 et 68 029 occurrences sans lien, les reçus de positions
  fournissent 5 262 et 67 887 correspondances fixes. Les 32 et 142 refus
  restent visibles. En incluant les conversions avec lien, il reste
  historiquement 32 et 154 refus, dont 13 non intégraux sur CVA6.
- **Paramètres et generate.** Les 546 et 5 800 paramètres implicites
  sont reliés aux indices d'itération et aux boucles de génération.
  Les identifiants générés hors de la forêt restent distincts des
  déclarations présentes dans le fichier.
- **Ports.** Les déclarations sont toutes liées. Les connexions nécessitent
  aussi le sens, la portée, les sélections et l'adaptation des expressions.
  Les 12 et 110 connexions historiquement non résolues le restent. Les 358
  et 1 284 adaptateurs de sortie n'ont pas d'instruction d'affectation
  indépendante. Les deux autres affectations sans syntaxe concernent le
  traceur de CVA6, ordinaux 69 et 71. Leur refus est conservé.
- **Sélections et membres.** Sur CVA6, les 1 783 accès membres sans nœud
  propre retrouvent les champs de la vue #401. Les 564 refus de sélection
  d'élément et les 2 refus de plage du contrat historique restent ouverts.
- **Faits implicites.** Chaque top a une identité d'instance sans ligne
  d'instanciation dans un parent. Les 49 autres cas de CVA6 sont 25
  opérateurs rattachés aux écritures composées, 22 variables marquées
  CompilerGenerated et 2 appels à new. Ces appels du traceur ont 13 et
  3 arguments. Il ne s'agit pas de deux affectations de texte retrouvées.

## Les éléments hors des familles historiques

Sur les 25 856 et 231 661 visites supplémentaires, 22 347 et 186 151 ont
un lien syntaxique. Parmi les autres, 2 657 et 40 853 références NamedValue
ont désormais une sorte de symbole, un nom et un chemin résolu. Une
identité de symbole ne prouve aucune influence fonctionnelle. Les 852 et
4 657 visites restantes sans lien ni ce complément incluent par exemple
des listes, arguments vides et déclarations implicites. Leurs ordinaux
restent présents. Des constructions sans rubrique propre dans le recensement
peuvent néanmoins être dans l'arbre de syntaxe.

## Les 20 554 positions brutes non appariées en H22

Un même littéral peut être lu comme plusieurs morceaux par le lexer brut
et comme un entier unique dans son contexte. C'est notamment le cas de
chiffres contenant `?`. Un autre exemple est une déclaration dans une
branche de compilation conditionnelle. Elle peut subsister dans le texte
attaché à une directive sans figurer dans le module élaboré.

| Localisation vérifiée en H23c | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Tokens bruts intérieurs à un littéral entier | 60 | 6 794 |
| Tokens bruts dans une directive ou un usage de macro | 4 022 | 9 678 |
| Total relocalisé sur le sous-ensemble H22 | 4 082 / 4 082 | 16 472 / 16 472 |

Ces deux lignes de localisation sont disjointes sur les corpus étudiés.
Chaque token brut a un texte conservé et un intervalle englobant vérifié.
Les 4 462 adresses d'origine et 237 adresses d'appel de macro font déjà
partie des intervalles du préprocesseur. Deux directives de
`registers.svh` dans une macro sont aussi observées à 22 sites d'expansion.
Ces 44 visites ont leur table distincte. La preuve porte sur ces positions
dans les fichiers chargés. On ne décide ni l'activité des branches ni
la fidélité des autres configurations. Les trois différences strictes
de découpage H21 subsistent. Voir le [protocole H23c](h22-h23.md).

## Limites par domaine du langage

| Domaine | Résultat observé | Limite à retenir |
|---|---|---|
| Modules, ports, déclarations, expressions, generate | Nœuds, positions et liens par instance, compléments lorsque disponibles | Cibles indirectes, sélections dynamiques, signes et ports composites encore partiels |
| always_comb, if, case et for | Les 428 blocs du contrat ont leurs chemins d'écriture. Un test sépare un défaut intermédiaire et des labels multiples | Pas de garantie d'exécution ou de valeur finale. Une boucle while ou repeat entraîne un refus de la vue spécialisée |
| always_ff, always_latch, événements | Texte et rattachements aux processus et événements présents | Aucun crédit nouveau de temporalité, d'ordonnancement NBA, d'exclusivité ou de priorité entre processus |
| Assertions immédiates et concurrentes | Les actions immédiates des blocs ciblés sont conservées. Les 268 visites ConcurrentAssertion de CVA6 ont un lien syntaxique | Aucune preuve de la propriété par conservation du texte. Les actions d'échec non vides sortent du contrat combinatoire |
| Packages, typedef, agrégats, fonctions, tâches | Déclarations syntaxiques présentes pour les formes rencontrées, dont 19 déclarations de package et 230 de fonction dans les arbres RV64 | Le recensement du top ne couvre pas toutes les déclarations de bibliothèque. Fermeture transitive, effets de bord et alias à tester |
| Macros et prétraitement | Sur RV64, les 15 290 tokens d'expansion ont une origine et un appel. Les octets de leur orthographe ont été retrouvés | Aucune garantie générale pour concaténation de macros, génération de chaînes, autres defines et includes non chargés |
| Classes, interfaces, modports, bind, DPI, contraintes, couverture fonctionnelle, synchronisation avancée | Deux déclarations de classe observées dans les arbres RV64. Pas de campagne dédiée de conformité pour ces domaines | Une forme absente du corpus ou non qualifiée reste inconnue. Elle ne constitue pas un échec démontré du frontal |

### Ce qu'il reste avant de parler de conservation intégrale

1. **Fidélité autonome H24.** Soumettre les vues à un lecteur indépendant
   sans sources, avec réponses attendues et mutations. Tester notamment les
   déclarations parentes, macros, alternatives et conversions. Mesurer
   séparément les résultats qui nécessitent les sources.
2. **Livraison H25.** Vérifier les réponses réellement reçues par l'agent,
   les coupes, la pagination et les liens entre prémisses. Un index disponible
   sur disque ne garantit pas la présence d'un champ dans la réponse.
3. **Sémantique H26.** Les 18 et 5 règles H20 restent inchangées. Priorités,
   valeurs à quatre états, temps et appels demandent des contrats dédiés.
4. **Généralisation.** Étendre les tests à d'autres projets, configurations
   et constructions. Les branches non retenues après prétraitement, les
   commentaires, les espaces et la totalité des directives ne sont pas
   reconstitués. Les 4 082 et 16 472 positions sans appariement H22 ont un
   témoin physique H23c. Leur interprétation et la fidélité de la source
   initiale octet par octet restent ouvertes.

Les contrôles partagent le frontal slang 12.1.0. Ils ne constituent pas
une certification indépendante du frontal, de la norme ou du CPU.
Aucun gain de coût, de précision ou de raisonnement d'un LLM n'est inféré.
