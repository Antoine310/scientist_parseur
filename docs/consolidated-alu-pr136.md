# PR136 — Audit consolidé des candidats résiduels historiques ALU

## Périmètre et méthode
Référence CV32E40P épinglée, top cv32e40p_alu, commit upstream b353438ff469c030c89f6804f3b24a2852880e8b. La PR135 a porté l'union archivistique à 98/98 ALU et 361/384 cœur. Ce jalon n'est pas une couverture sémantique du design. Ici on vérifie la reproductibilité et la réconciliation des candidats, pas une preuve fonctionnelle globale. Le cœur n'est pas consolidé dans cette PR; les producteurs spécifiquement hors de la famille historique (p. ex. NBA PR130, vues PR131/132) ne sont pas assimilés à des preuves résiduelles.

Runner standalone : nouvelle référence PR67 ; en CI : même référence fraîche que les producteurs antérieurs, PR80/PR67, aucune relecture d'un ancien résultat pour fabriquer un candidat. Réexécuter audit_residuals (PR95), audit_capture et les 26 producteurs du registre fixe PR96–101,111–125,128,129,133–135 sur les mêmes objets AST/index/graphe. Contrôler leur non-mutation persistante après chaque appel, SHA256 des fichiers d'entrée avant/après, replay exact des inventaires historiques. Pas de cache partagé entre appels et pas de nouvelle extraction par producteur.

Conserver intégralement les 26 rapports producteurs, le rapport PR95 et le census dans des fichiers distincts. Chaque cellule de la matrice est candidate, refused ou not_observed_in_producer. Les deux premières ont ordinal et digest de la ligne exacte, candidate a aussi digest du candidat. Les digests des objets JSON utilisent JSON sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",",":"); les digests fichiers portent sur les octets. L'identité de provenance se limite à cette élaboration, aux empreintes et à l'AST path ; pas d'authentification ni vérification des includes transitifs. Les 83 lignes producteurs hors inventaire restent archivées mais ne contribuent pas au résultat.

Réconcilier ID flat, propriétaire, source et contexte avec PR95 et census, ast_path lorsqu'il est fourni, cible historique partial zéro arête et zéro constante. Recalcul séparé des coordonnées de destination depuis les déclarations logic descendantes [N:0] (scalaire, mot, sélection bit/lane ou range); adaptateur explicite PR121 pour lane2 bits, aucun aplatissement des autres relations. Les modèles arithmétiques, logiques, valeurs locales et prédicats restent dans leurs payloads natifs, non fusionnés en graphe. Toute divergence structurale provoque une erreur. Zéro candidat = uncharacterized; un candidat = single_candidate; plusieurs = unresolved_multiple_candidates, sans choisir arbitrairement ni déclarer équivalents les modèles. La baseline de validation exige exactement une admission par ID; l'absence de co-admission n'est pas une preuve d'absence de contradiction sémantique. Les refus d'un producteur plus restrictif ne contredisent pas l'admission d'un autre. Les coordonnées communes à plusieurs occurrences distinctes sont listées, sans conclure que les writers sont simultanément actifs ni que le recensement des writers est complet. Les 133 occurrences du census hors capture historique (no_selection_syntax_in_operands) ne sont pas déclarées couvertes.

## Oracle de régression et validation attendue
Oracle d'IDs/raisons gelé depuis les archives CI PR135 15385298708 (pas un oracle de vérité RTL). Les 27 rapports (PR95 et 26 producteurs) de cette archive ont les mêmes trois hashes d'entrée. En CI, comparaison supplémentaire exacte des 27 rapports JSON réexécutés avec les rapports frères du même run, après contrôle des SHA256 d'entrée (et des digests de détail lorsqu'ils existent). Standalone : comparaison fraternelle non demandée, 26 producteurs effectivement réexécutés, mêmes contrôles de matrice, oracle d'identités et coordonnées. Les contrôles et oracles comportementaux/formels historiques restent exécutés dans leurs workflows ; pas de nouvelle simulation ou requête Z3 spécifique à l'agrégation.

| Famille / producteur | IDs admis |
|---|---:|
| PR97 addition étendue zéro |31|
| PR100 comparaison |4|
| PR101 ordre signé |4|
| PR112 shift |2|
| PR113 shift signé |6|
| PR115 conversion constante |32|
| PR121 concat packed |8|
| PR129 composition de sélection |3|
| PR133 mux enum |3|
| PR134 composition $high |4|
| PR135 mux signé64 |1|

98 IDs, 26 producteurs dont 11 contributeurs, 2548 cellules (98 admissions,72 refus,2378 non observées), 253 lignes producteurs au total dont 170 liées au résidu et 83 hors inventaire; 98 single_candidate, zéro multi-candidat attendu. 633 positions de destination avec multiplicité des occurrences, 561 coordonnées distinctes, 40 coordonnées recouvertes (32 shift_right_result et8 shuffle_byte_sel). Ces recouvrements ne sont pas des conflits prouvés. Census 612 occurrences dont479 capturées et133 hors capture, PR95 479 flat dont254 supported,127 récupérées historiques,98 résiduelles. Graphe flat 479/254/225/477 inchangé. 40 tests ciblés,2895 suite attendus. Budgets:32 rapports,20000 lignes cumulées,16 Mio par rapport, déclarations de max64 bits par dimension (jusqu'à2 dimensions); pas un quota CPU/RSS. Les 50 jobs existants restent en place. Aucun résultat PR136 acquis avant exécution sur le SHA publié.

## Limites et suites
98/98 est l'inventaire PR95 ALU, non la couverture de toutes ses assignations, des appels, des autres familles SystemVerilog, des valeurs X/Z, de la faisabilité des gardes, des omissions du walker, du temps, des writers, de l'équivalence RTL ou de l'influence fonctionnelle. Les 127 récupérations antérieures et les 254 lignes flat supportées ne sont pas réévaluées sémantiquement ici. Aucun nouveau candidat ni promotion, aucune vue MCP supplémentaire. Les 23 résiduels cœur restent à traiter et l'audit consolidé cœur est ouvert. PR123-PERF-OBS-01, includes transitifs, InstanceArray, X/Z, omissions, frontières CLI/MCP et jointures typées, temporalité, hiérarchie, CPU/ISA et évaluation comparative IA restent ouverts.
