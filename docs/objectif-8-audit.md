# O8-A — Audit des fonctions de consultation

## Contrat et oracle figés avant les requêtes

Le [microcircuit](../benchmarks/o8a/design.sv) distingue trois unités de
comptage. Les sites source de store_bit sont cell_i ligne 8 et spare ligne 18.
Pour audit_top avec EXTRA=0, les instances actives sont audit_top.a.cell_i
et audit_top.b.cell_i, toutes deux issues de la ligne 8. Avec EXTRA=1,
audit_top.optional_lane.spare s'ajoute. Le commentaire ligne 20 n'est
jamais une instance. Une égalité de cardinalité ne valide pas les identités.

- Interface de store_bit, entrées clk, en, d et sortie q. INV vaut zéro
  par défaut et un dans les deux channel. Ne pas confondre défaut et valeur effective.
- Écriture de q ligne 4 sous en sur front montant de clk. Le nom local
  clk est relié à ca via a et cb via b. Les deux noms q ne désignent pas
  le même registre physique. Une requête sur ghost doit rester distincte.
- mid relie a.q à b.d. Une modification de store_bit concerne les définitions
  channel et audit_top par instanciation transitive. Ne pas conclure
  qu'elle change result, ni qu'une traversée ca vers cb prouve une faute CDC.

Observer séparément la CLI structurelle RTLPrep de #450 et hdl-kgraph
7b77bab5 par défaut. Pour HDLxGraph, examiner le code de récupération
et les prérequis, sans modèle ni inférence. Conserver les incompatibilités.
Ce contrôle local ne reproduit pas les benchmarks externes O8-F.

## Résultats et périmètre

**Décision pour O8-B.** Préparer une consultation inverse « qui instancie
cette unité et qu'une modification pourrait-elle toucher ? ». Renvoyer
séparément sites source, instances élaborées et ancêtres actifs, avec
ancrages et motifs d'exclusion connus. Marquer la profondeur, les
alternatives, les limites et la configuration. Réutiliser l'index et
les relations de ports avant de créer un nouvel outil ou index.

| EXTRA | Sites source de store_bit selon hdl-kgraph | Instances RTLPrep actives de store_bit | Horloges suivies dans les liaisons RTLPrep |
|---|---|---|---|
| 0 | channel.cell_i (8), audit_top.spare (18) | a.cell_i, b.cell_i | ca, cb |
| 1 | mêmes sites | a.cell_i, b.cell_i, optional_lane.spare | ca, cb, ca |

Préfixe audit_top omis pour les chemins actifs du tableau. Les deux
exécutions du comparatif produisent le même JSON. Le profil 1 change
seulement le défaut de EXTRA dans une copie temporaire. Aucune conclusion
sur les surcharges en ligne de commande. Les observations hdl-kgraph
retenues sont identiques entre profils. Son mode syntaxique répond à une
question sur les définitions. En particulier, la profondeur directe vers
audit_top vient de spare, désactivé dans le profil 0. Le chemin par
channel reste actif. Un décompte de deux dans chaque outil au profil 0
masquerait cette différence.

### Matrice de consultation

**E** indique une exécution locale sur les deux profils, **U** une
méthode isolée sur doubles de test, **S** une lecture de source,
**P** un résultat publié par les auteurs et **?** un point non établi.
Les colonnes ne constituent pas un classement. Les références et les
commandes sont données après le tableau.

| Intention, exemple et contrôle négatif | RTLPrep | hdl-kgraph | HDLxGraph |
|---|---|---|---|
| Orientation et identité, store_bit, ghost et commentaire phantom | E · query tree par chemin actif. Signal ghost sous audit_top introuvable, sortie 2. | E · instances-of par nom, ghost retourne [] et code 1. S · find_module, search_nodes et unresolved_stubs. | S · search_ast classe des blocs. Une liste vide peut aussi venir de la connexion absente. ? Catalogue de profils. |
| Hiérarchie et paramètres, deux cell_i, branche spare inactive, INV redéfini | E · chemins, coordonnées et directions des quatre ports dans rtl_index. La référence à INV ne suffit pas pour donner sa valeur. | E · port_map sur la définition donne les directions et le défaut INV=0. ? Valeur effective par instance dans ce mode. | S · classement module et bloc. ? Équivalence avec les chemins élaborés et valeurs effectives. |
| Producteurs et lecteurs, mid et homonymes q | E · fanout de mid jusqu'à result en cinq arêtes orientées. Deux q actifs distincts au profil 0. | E · drivers mid donne a, option --readers donne b. Pour q, channel.q ligne 8 et store_bit.q ligne 4. | S · search_dfg part du nom ASTSignal, inspecter toutes les racines avant toute désambiguïsation. |
| Impact, changement de store_bit, branche inactive | E · ancêtres accessibles par les parents de l'arbre. Le parcours de mid ne mesure pas l'effet d'une modification du module. | E · impact rapporte channel et audit_top à profondeur 1 dans les deux profils. | U · arbre amont borné. ? Impact aval d'un changement d'unité. |
| Comportement, en faux, domaine local clk partagé | E · les liaisons scalaires rejoignent ca ou cb. register_flow distingue les deux branches mais laisse le membre droit inconnu. | E · clock-domains indique degraded, une entrée collapsed et les alias ca et cb. cdc retourne [] dans les deux profils. | S · graphe de flux et ancrages. ? Correspondance des fronts par instance et faisabilité. |
| Justification, origine ligne 4 et preuve de priorité | E · ligne, garde et front locaux. [Vues de preuve et dette](roadmap-pilotage-2026-12-08.md) à relier séparément. | E · coordonnées, confiance et cible résolue pour les sites. Une confiance de 1 ne certifie pas l'activation. | S · search_ast livre fichier et bornes de ligne, search_dfg utilise des ancrages. ? Preuve formelle associée. |
| Limites et reprise, profondeur ou données indisponibles | E · trace indique truncated=false sur mid à profondeur 5. [#446](objectif-8-fidelite.md) conserve un fait manquant même en intégral. | E · [] de cdc doit être lu avec le diagnostic de clock-domains. S · pagination de who_instantiates. | U · profondeur 1 et budget d'un nœud arrêtent l'expansion. S · repli sur ancien schéma. |

### Résultats négatifs à conserver

- **O8-C-INV.** Sur les cinq occurrences cumulées des deux configurations
  (les profils se recouvrent), expressions donne BinaryXor avec d et une
  conversion de la référence INV. La dernière NBA de register_flow indique
  unknown avec condition_unresolved_symbol. Le chemin sans écriture
  locale ne démontre aucun maintien global. Réconcilier ces deux vues
  avec un oracle de valeur effective, de type et de largeur avant tout résumé.
- **O8-B-CDC.** Dans les deux profils, la remontée des liaisons scalaires
  est un contrôle propre au microcircuit. Une liste vide de suspects,
  des horloges déclarées distinctes ou un chemin structurel ne suffisent
  à prouver ni sûreté ni erreur. Inclure les pertes d'identité dans les tests.
- **O8-D-LIMIT.** Distinguer une feuille, un cycle et l'arrêt par plafond.
  Tester les continuations et signaler les informations écartées.

## Reproduction

[Script](../scripts/audit_o8_access.py) et [tests](../tests/test_o8_access.py).
Oracle du commit 0a6921c. Python 3.11.18, slang 12.1.0+42710c788.
Depuis la racine, la CI ne requiert que le bras RTLPrep. Les six mutations
contrôlent l'identité, l'horloge, la ligne, l'origine, la garde et l'opérateur.

```sh
python -m pytest -q tests/test_o8_access.py
python -m scripts.audit_o8_access > rtlprep.json
```

**Comparaison locale optionnelle.** [hdl-kgraph 2.5.0](https://github.com/hdl-tools/hdl-kgraph/tree/7b77bab5b546a0a4bd430bbaa17679401a3f4da6)
en mode par défaut sans enrichissement, [GraphQuery](https://github.com/hdl-tools/hdl-kgraph/blob/7b77bab5b546a0a4bd430bbaa17679401a3f4da6/src/hdl_kgraph/storage/query.py#L160-L416).
Utiliser un checkout propre hors dépôt à ce commit dans KG, uv 0.13.9
et le verrou du projet. Les bases temporaires sont indépendantes.

```sh
test "$(git -C "$KG" rev-parse HEAD)" = 7b77bab5b546a0a4bd430bbaa17679401a3f4da6 || exit 1
(cd "$KG" && uv sync --frozen --no-dev --python 3.11.18)
python -m scripts.audit_o8_access --hdl-kgraph "$KG/.venv/bin/hdl-kgraph" > both.json
sha256sum rtlprep.json both.json
```

Empreintes des sorties locales dans cet ordre. Le script interroge build,
query instances-of, drivers, clock-domains, cdc, impact et GraphQuery.port_map.

```text
e13e98e0fa401d981158f9078efd7dc9646549d901cdcec7734c8d9587017809
cf7404c2ad71380487423037ddef6145bf7675205d8610dbb6bfd9a6a459f942
```

### HDLxGraph

[P · article v2, tableau I](https://arxiv.org/abs/2505.15701v2).
Pour la configuration complète du tableau, les auteurs donnent MRR
0,6671, Pass@1 23,72 % et ROUGE-L F1 0,205. Sans AST, le MRR descend
à 0,1342, sans DFG à 0,6312. Les tâches et métriques diffèrent.
Reprendre l'idée des ablations structure, flux puis comportement sur
les mêmes questions. Ces chiffres ne prédisent aucune économie de tokens.

[S · code lu à f32c6ae1](https://github.com/UMN-ZhaoLab/HDLxGraph/blob/f32c6ae1ec3edddb539caa16cd48e4bd085f4d69/rag/neo4j_rag.py#L224-L610).
Le classement AST combine similarités module et bloc et bonus de signal.
La décomposition de la requête appelle generate_func. Le parcours DFG
cherche les racines puis remonte avec des bornes. Inclure les appels
préparatoires dans les coûts. Le [script de collecte](https://github.com/UMN-ZhaoLab/HDLxGraph/blob/f32c6ae1ec3edddb539caa16cd48e4bd085f4d69/scripts/download_verilog_database.py#L33-L68)
emploie des clones superficiels et liste des dépôts en attente. Épingler
chaque entrée avant O8-F. Neo4j et Mill absents localement. Aucune
importation Scala, recherche vectorielle, génération ou reproduction
intégrale du papier. Aucun test de HDLxGraph sur le RTL du microcircuit.

**U · vérification limitée du parcours.** Dans une copie isolée de la
méthode _build_upstream_tree (lignes 393–445 du fichier ci-dessus,
SHA-256 du fichier complet e2ee46388de278fdb75733972c6557967b0c755f946dce391e0d745c30b9ba2a),
remplacer les accès à la base par deux doubles. _get_anchor renvoie
un dictionnaire vide. _get_upstream_nodes renvoie les premiers voisins
selon la borne, avec pour seul champ id. Voisins ordonnés de a = [b,c],
de b = [a], de c = []. Appeler sur la racine a.

| Profondeur, nœuds, branches | Enfants directs observés | Retour b vers a |
|---|---|---|
| 3, 20, 2 | b, c | cycle marqué |
| 1, 20, 2 | b, c | non parcouru |
| 3, 20, 1 | b | cycle marqué |
| 3, 1, 2 | aucun | non parcouru |

Le résultat concerne cette méthode isolée. L'interface complète pourrait
apporter d'autres diagnostics. O8-F reste ouvert, y compris les quatre
questions agent sur le corpus d'origine de hdl-kgraph.
