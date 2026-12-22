# O8-F8 à F13 · Comparaison des représentations internes

## Plan gelé avant extraction

Base #478. Intercaler cet audit avant la compacité avec provenance et
le transfert aux deux processeurs. Conserver intégralement le panel
[des parents](objectif-8-parents.md), y compris ses résultats négatifs.

1. Inventorier statiquement le schéma et les requêtes de hdl-kgraph
   [7b77bab5](https://github.com/hdl-tools/hdl-kgraph/tree/7b77bab5b546a0a4bd430bbaa17679401a3f4da6).
   Une catégorie déclarée ne garantit aucun fait extrait.
2. Capturer les nœuds et arcs natifs avec leurs attributs, leurs répétitions
   et leur provenance, sans modifier les extracteurs officiels. Garder les
   deux configurations séparées et vérifier les huit SHA d'entrée.
3. Comparer les ensembles de faits normalisés aux deux oracles F4, dans
   les deux sens. Clés de site sur ce banc sans collision uniquement :
   module propriétaire, nom local de l'instance et type cible. Mesurer
   séparément les occurrences élaborées, les types, les ports orientés
   et les sites. Ne pas déduire une absence matérielle d'une vue vide.
4. Examiner les liaisons et les pertes de précision, avec exemples
   ancrés et contrôles négatifs. Aucune équivalence fonctionnelle présumée.
5. Cartographier statiquement AST, DFG et recherche de HDLxGraph en
   conservant les blocages F2. Aucun appel de modèle ni import de base.
6. Consolider la matrice, les limites et les priorités de transfert.
   Ne pas étendre ces résultats à la réserve indépendante.

## Oracles distincts des graphes

Chaque fichier déclare le module homonyme, avec d en entrée et q en
sortie. Chaque site F4 lie les deux ports. Les six sorties d'instances
de fabric vont sur q[0] à q[5] dans l'ordre des lignes 2 à 7. Dans
pair_lane, head relie d à mid et tail relie mid à q. Les autres sites
relient d à q. Sur les 12 sites textuels, 11 sont actifs par profil
et donnent 13 occurrences non racines. Seul marker est inactif pour
TAG=0. Attendre 24 liaisons syntaxiques, 22 par sites actifs et 26 par
occurrences actives. Les deux substitutions explicites sont FLIP=1
sur tail et TAG=TAG sur s. Distinguer expression, valeur effective et
signal. Le banc ne contient aucun processus cadencé ni traversée CDC.

### Lecture du schéma F8

Dans schema.py, Node porte identité, espèce, noms court et qualifié,
fichier, intervalle de lignes, langage et attributs. Edge porte source,
destination, espèce, confiance et attributs. Le stockage SQLite recharge
un MultiDiGraph (storage/sqlite_store.py, méthode load). Plusieurs arcs
entre les mêmes extrémités peuvent donc être pertinents.

| Famille | Vocabulaire ou requête du dépôt tiers | Vérification nécessaire |
|---|---|---|
| Hiérarchie | instance, instantiates, unresolved_stubs | Résolution, branches inactives et multiplicité |
| Déclarations | declares, port, signal, parameter | Portée, direction, forme et valeur |
| Liaisons | connects, parameterizes, port_map | Port formel, expression réelle et indice |
| Flux | drives, reads, signal_drivers | Sens des arcs, gardes, conditions d'exécution |
| Temps | clocked_by, resets, clock_domains | Banc cadencé indépendant |
| Provenance | uses_macro, defines_macro, includes | Expansion et coordonnées physiques |

L'archive schema.json indique les lignes de déclaration et les empreintes
des quatre sources inspectées. Les requêtes d'impact ou de domaines
d'horloge ne constituent pas une preuve d'influence ou de sûreté CDC.

## #479 · O8-F8 — Inventorier le schéma interne de hdl-kgraph

Base #478 1495dc0fa198f119a3af9350c485e11699ad7845. Inventaire statique épinglé de 43 types de nœuds, 24 types de relations, 17 méthodes publiques de GraphQuery. La présence dans le schéma ne démontre aucune extraction sur le banc.

Validation locale, actionlint et pytest (4695 passed, 10 skipped in 18.34s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Capturer les deux graphes natifs sans confondre schéma et observations.

### F9 · Extraction reproductible

Dans l'environnement de F6, lancer python -m scripts.export_graph_panel
avec le chemin du dépôt hdl-kgraph puis celui des roues isolées.
La CI archive graphs.json dans rtlprep-rq-o8-graphs. RTLPrep exécute
deps avec les options par défaut et conserve les deux JSON index et
dépendances. Le tiers recharge la base via SqliteStore.load et sérialise
les nœuds, les arcs avec clé de multigraphe et les diagnostics par fichier.
Les temps, le stockage SQLite et les structures intermédiaires de parsing
sont hors de cette capture. Les sources communes sont identifiées par SHA.

Sur chacun des deux profils, hdl-kgraph expose 53 nœuds de 8 catégories
et 114 arcs de 8 catégories, dont 24 connects et 12 instantiates.
Les 30 nœuds du graphe principal RTLPrep sont des signaux par occurrence.
Ses 34 arcs incluent 13 entrées, 13 sorties et 8 dépendances de données.
Les informations annexes, dont les sélections, sont conservées séparément.
La différence de cardinalité brute ne mesure aucune perte de connaissance.

## #480 · O8-F9 — Extraire les graphes natifs des deux profils

Base #479 bd750f12b7b39d1cd0a4f1306dc889a0f37a1142. Par profil, 53 nœuds et 114 arcs hdl-kgraph, 30 signaux et 34 arcs dans le graphe principal RTLPrep. Les clés des arcs parallèles, attributs, index et vues annexes sont préservés. Ces dénominateurs ne sont pas interchangeables.

Validation locale, actionlint et pytest (4696 passed, 10 skipped in 15.17s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer les faits, les sites et les occurrences avec les deux oracles.

### F10 · Unités comparables

Le comparateur ne consulte pas les réponses du benchmark de parents.
Il lit les déclarations, les instances et les arcs des deux exports.
Dans facts.json, scores est orienté observation vers oracle. Dans overlap,
missing signifie présent uniquement chez hdl-kgraph, added uniquement
dans la projection RTLPrep. Les ensembles de ports sont identifiés par
type de module, nom et direction. Ils ne qualifient ni largeur ni signe.
Les occurrences RTLPrep sont comparées à part avec leurs chemins complets.

| TAG | Modules communs | Ports orientés communs | Sites communs | Site syntaxique supplémentaire |
|---|---:|---:|---:|---|
| 0 | 7 | 14 | 11 | selector.chosen vers marker |
| 1 | 8 | 16 | 11 | selector.pass vers bypass |

Le type marker et ses deux ports demeurent dans la vue syntaxique sous
TAG=0. Sous TAG=1, bypass reste actif via fabric.fixed_path. Dans chaque
profil les 14 chemins RTLPrep concordent avec F4. Un écart prévisible de
périmètre ne doit pas être compté comme erreur du moteur.

## #481 · O8-F10 — Comparer déclarations et sites aux deux oracles F4

Base #480 322719d78d766546bbb1ee7d319ec12a0def3adc. Chaque profil partage 11 sites, avec 14 puis 16 ports orientés communs. Les deux sites de selector distinguent les périmètres. Les 14 chemins RTLPrep de chaque profil concordent avec la référence indépendante.

Validation locale, actionlint et pytest (4698 passed, 10 skipped in 16.91s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Qualifier les liaisons, sélections et paramètres avec des tests de mutation.

### F11 · Où sont les indices ?

Le fichier bindings.json conserve le chemin, le type parent, le nom
local, le type cible, le port, la base et la sélection rejointe. Pour
fabric.a.q, l'arc principal vise fabric.q. La sélection statique de la
ligne 2 de fabric.sv indique le bit 0. Le connecteur tiers stocke
directement q[0] dans expr_text. Le même phénomène concerne six sorties.

La jointure locale impose une écriture et une sélection uniques par
fichier, ligne et signal, et vérifie le contexte et le site F4. Un index
manquant reste un écart. Cette règle est limitée au banc à un site par
ligne. Pour le transfert, exiger une identité d'occurrence vérifiée et
traiter explicitement concaténations et index dynamiques. RQ1-LOC-01 reste
applicable. Les six écarts sont des bases moins précises, pas six fils
supplémentaires. Les 26 occurrences sont conservées avant projection
sur 22 liaisons par site. Les 2 liaisons du site inactif restent visibles
dans la vue syntaxique. Les textes TAG et 1 de parameterizes ne prouvent
pas les valeurs élaborées.

## #482 · O8-F11 — Localiser les écarts de précision des liaisons de ports

Base #481 33a453bc1be427935789ed91fbf4a2a1bb88e269. 16/22 liaisons actives exactes par profil avec les arcs seuls et 22/22 après jointure des sélections, 24/24 liaisons syntaxiques côté tiers. La jointure est limitée aux sites non ambigus du banc. Valeurs effectives à qualifier séparément.

Validation locale, actionlint et pytest (4701 passed, 10 skipped in 16.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Identifier les mécanismes distincts de HDLxGraph par inspection statique.

### F12 · HDLxGraph, chemins de recherche distincts

[Révision F2](https://github.com/UMN-ZhaoLab/HDLxGraph/tree/f32c6ae1ec3edddb539caa16cd48e4bd085f4d69).
La commande python -m scripts.map_hdlx_graph avec le chemin du dépôt
contrôle neuf sources et le manifeste F2 sans importer le logiciel.
hdlx.json conserve SHA, lignes de méthodes, paramètres par défaut et
indices textuels. Ces derniers servent à retrouver le code inspecté.

| Étape | Source | Mécanisme observé et limite |
|---|---|---|
| Import | graph_storage/netlist2neo4j/src/Main.scala 451–480, Neo4jImporter.scala 334–490 | Import conditionnel. DFG_FLOW relie les nœuds, REFERS_AST_SIGNAL et ANCHOR_BLOCK relient signal et bloc. La présence d'un lien n'établit pas son unicité. |
| Extraction de flux | DFGExtractor.scala 16–40 et scripts/extract_dfg.py 99–136 dans netlist2neo4j | Le chemin examiné reconnaît des affectations ligne par ligne et écarte les sources de même nom que la destination. Tester les retours sur soi et les expressions multilignes avant transfert. |
| Recherche AST | rag/neo4j_rag.py 224–348 | Décomposition de la demande, deux classements par similarité, 30 modules et 200 blocs par défaut. Jointure par appartenance, moyenne des similarités avec bonus signal de 0,05 plafonnée à 1, puis 10 résultats. Le filtre strict est facultatif. |
| Recherche DFG | même fichier 350–445 et 494–580 | Départ par nom de signal, remontée des prédécesseurs, ancres, cycles et limites par défaut de 4 niveaux, 300 nœuds et 8 branches. Un nom seul ne fixe pas une instance élaborée. |
| Évaluation | hdlsearch/run_benchmark.py 418–456, 567–620 | Le chemin examiné interroge Module, Signal ou Block par cosinus. Ne pas attribuer automatiquement ces scores au classement AST précédent. |

Pistes à tester séparément dans RTLPrep : conserver les références
signal → affectation → source avec leur instance, offrir un parcours
amont borné avec motifs d'arrêt et comparer le classement à une recherche
lexicale sur les mêmes candidats. Distinguer une correspondance textuelle
d'une identité résolue. Les schémas de repli historiques restent distincts.
Aucun serveur Neo4j, calcul d'embedding, exécution HDLxGraph ou score
de récupération. Les écarts de dénominateurs et l'injection F2 restent ouverts.

## #483 · O8-F12 — Distinguer recherche AST, flux amont et évaluation HDLxGraph

Base #482 45c85057e0953e56c1b30ae483f70fe05d9e24c8. Inspection statique de neuf sources épinglées et du manifeste F2. Le classement AST combine module, bloc et signal. Le parcours DFG et le lecteur de benchmark suivent des chemins distincts. Aucune exécution HDLxGraph ni inférence de performance.

Validation locale, actionlint et pytest (4702 passed, 10 skipped in 18.48s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Consolider la matrice des connaissances et prioriser les mécanismes transférables.

### F13 · Matrice de décision

Mesures du panel F4. Les termes « observé » et « non évalué » sont relatifs
aux vues exportées. HDLxGraph est traité à part en F12. Les nombres par
profil ne sont pas des taux de couverture du code RTL.

| Information | RTLPrep | hdl-kgraph | Conséquence pour la livraison |
|---|---|---|---|
| Hiérarchie | 14 chemins avec racine, 11 sites actifs | 12 sites syntaxiques | Séparer configuration et présence textuelle |
| Ports | 14 puis 16 déclarations orientées par type actif | 16 par type déclaré | Ne pas supprimer la branche inactive de la source |
| Signal mid | fabric.a.mid et fabric.b.mid | pair_lane.mid | Conserver identité de déclaration et chemins |
| Liaisons | 16/22 précises sans sélection, 22/22 après jointure | 24/24 textes sur les sites syntaxiques | Livrer directement base, sélection et provenance |
| Substitutions | FLIP référencé dans six expressions, valeur à qualifier | Deux expressions de surcharge nommées | Exposer séparément texte, forme, conversion et valeur |
| Flux | 8 arcs data et 8 expressions par profil | 3 processus continus avec lectures et écritures | Même paire d'extrémités possible pour trois opérations différentes |
| Macro | Instance active, ligne 3, colonne inconnue | Définition et usage explicites de PLACE_UNIT | Relier site développé et origine sans inventer la colonne |
| Gardes et temps | Branches de génération uniquement | Branches syntaxiques | Aucun verdict sur reset, priorité, horloges ou CDC |
| Recherche et coût | Réponses riches, coûts F7 | Réponses plus compactes sur F7 | Comparer aussi les projections à contenu égal |

La vérification de matrix.json relit les extrémités et les expressions.
Pour bit_cell, le XOR avec référence FLIP, pour bypass l'identité et pour
marker l'inversion partagent la structure locale d vers q. Les arcs reads
et drives observés ne permettent pas seuls de choisir l'opération.
Compter séparément les arcs dérivés de connects. Aucun résultat de preuve,
de simulation de comportement ou d'évaluation d'agent dans ce lot.

### Reprise du lot différé

1. **Priorité immédiate, vue compacte.** Restituer parents et instances
   avec une référence d'instantané ouvrable, coordonnées partielles,
   refus et distinction entre relation syntaxique et active. Mesurer
   le surcoût des références face aux témoins F7.
2. **Lecteur indépendant.** Vérifier les doublons, les scopes generate,
   les coordonnées absentes et les refus interprofils. Pour les liaisons,
   préserver la sélection, la référence d'expression et le motif d'inconnu.
3. **Transfert.** CV32E40P puis CVA6 RV64 épinglés, inventaire indépendant
   des sites et des chemins, puis bilan commun des pertes et des coûts.
   Ne pas étendre sans contrôle la jointure par ligne de F11.
4. **Dettes maintenues.** Banc cadencé, macros imbriquées, preuves et
   observations consultables, cache et incrémentalité, classement lexical
   contre recherche structurée, comparaison externe et réserve H. Aucun
   changement des dénominateurs historiques ni décision anticipée RQ4.

## #484 · O8-F13 — Consolider la matrice des connaissances et le plan de transfert

Base #483 d845bb9136ab07fcd1e00ea99ef6c191c150bdfe. Contrôle des 8 expressions actives et des 3 processus syntaxiques par profil. Les extrémités seules ne distinguent pas identité, inversion et XOR. Les domaines temporels, CDC et performances LLM restent hors mesure.

Validation locale, actionlint et pytest (4703 passed, 10 skipped in 17.07s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Retour à la vue compacte avec provenance, lecteur indépendant puis transfert CV32E40P et CVA6.
