# PR131 — Snapshot de connaissances locales CLI/MCP

## Base et portée
#130 fusionnée sur aaf75442be3297ca4a1cbb7f86df9f42ae5284a2, arbre b989c9e7248539934cbb3ab0df9337c76bad1478, CI push 46395736066 50/50. Artefacts 15368185682 et 15367880369 CRC OK; trois digests PR130 exacts, 32 processus/95 sites/250 valuations, mutation attendue, 12 Z3 (7 UNSAT/5 SAT). Clôture permanente 7275130003. Union indicative résiduelle PR95 inchangée : ALU90/98 et cœur352/384.

Première version volontairement limitée à deux producteurs existants : PR129 (candidats de composition de sélection et refus) et PR130 (tables binaires d'un target packed explicitement choisi). Pas de nouvel interpréteur, pas de promotion, pas de fusion des catégories. Les autres producteurs et modes exploratoires restent à intégrer. Correction de publication de l'index RTL du core et de l'ALU dans l'artefact partagé PR80.

## Publication opérateur hors ligne
Depuis un dossier de trois artefacts deps de la même élaboration, non tronqués :
```bash
python -m rtlprep knowledge-build reports/core/static --out reports/knowledge/core.json --packed-owner cv32e40p_core.id_stage_i.register_file_i --packed-target cv32e40p_core.id_stage_i.register_file_i.mem
```
La sélection est active par défaut ; --no-selection permet le canal NBA seul. Owner et target doivent être fournis ensemble. Aucun outil EDA ni accès réseau dans la publication; audits Python PR129/130 exécutés explicitement hors serveur. Identité top/fingerprint, rejeu historique et SHA256 exacts des trois entrées avant/après, digests des rapports conservés. Écriture exclusive atomique, aucun écrasement, snapshot versionné séparé. Ce n'est pas une signature, ni une preuve d'origine ou de correspondance aux includes transitifs.

## Consultation
```bash
python -m rtlprep knowledge reports/knowledge/core.json --category selection_composition --assignment-id 398
python -m rtlprep knowledge reports/knowledge/core.json --category packed_nba --target cv32e40p_core.id_stage_i.register_file_i.mem --outer-index 31
python -m rtlprep mcp --knowledge reports/knowledge/core.json --index reports/core/static/rtl_index.json --graph reports/core/static/rtl_dependencies.json
```
Le serveur attend le client stdio. L'outil rtl_knowledge n'existe que si le snapshot est configuré ; les autres outils restent inchangés. Appels structurés identiques à CLI/API : category, target exact (destination, pas source ou sous-chaîne), status candidate/refused, assignment_id (sélection uniquement), outer_index (NBA uniquement), limit/offset. Refus PR129 : target non établi, filtrer par ID ou statut, pas par nom de cible supposé. Canal non publié -> total null, non zéro ; canal publié sans correspondance -> total 0. Lanes non observées restent distinctes de local_hold. Pas de nouvelle inférence de preuve, ni d'exécution ou de chemin fourni par agent. Les payloads originaux, pointeurs AST, coordonnées, événements, ordres locaux et lieux source sont conservés. Limites explicites : modèles binaires locaux, pas de causalité, latence, équivalence, writers globaux, couverture de design. Aucune vérification d'actualité des sources par la requête elle-même ; rtl_capabilities conserve le statut du manifeste si fourni et annonce les artefacts effectivement liés par hash. Mélange top/empreintes/hashes incompatibles, y compris census, refusé. Le serveur ne recalcule pas les audits, mais contrôle la structure des rapports stockés.

## Budgets et validations
Admission snapshot <=16 Mio, index <=12 Mio, graphe <=64 Mio, AST <=256 Mio; réutilisation des gates JSON existants. Page 1..100, JSON compact ASCII <=256 Kio, dépassement refusé (réduire limit, pas de troncature de ligne). Ces bornes ne sont pas quotas mémoire/CPU. Contrôles schema, provenance, digest, counts, identités, paires, domaine de garde, ordre et action finale, refus et limites. Ne pas confondre contrôle structurel avec certification mathématique des payloads importés : le snapshot est une donnée non authentifiée. Le runner confronte les rapports à des producteurs frais et validés séparément.

43 tests ciblés attendus, 2705 suite locale attendue. Trois snapshots issus de fixtures réelles et du core épinglé : selection-fixture 6 candidats, nba-fixture 2 processus, core 10 lignes sélection (4 candidats,6 refus) et32 processus NBA. Pagination complète par catégorie, filtres indépendants (ID398=38 paires, lane31=8 décisions, refus=6, cible courte sans correspondance), canal absent, erreurs de catégorie/pagination/filtre, empreintes d'entrée inchangées, égalité complète des payloads PR129/130 et CLI/API/SDK MCP stdio, vérification du schéma d'outil (aucun chemin). Tous les jobs historiques conservés, pas de nouveau Z3 car aucune nouvelle sémantique. Validation à exécuter, pas de résultat PR131 acquis à l'écriture.

Dettes : audit consolidé PR95, vues des autres producteurs et frontières de trace, strict vs exploratoire, provenance includes transitifs, vraie équivalence RTL, CDC, propagation intercycle/hierarchique, InstanceArray, quatre états, IA et benchmarks. Pas d'extension du périmètre par extrapolation.
