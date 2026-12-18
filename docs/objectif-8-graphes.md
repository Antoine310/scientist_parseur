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
