# PR145 — Audit consolidé des candidats résiduels historiques cœur

## Périmètre et provenance
Base #144 clôturée : main 5280cdb01c9dd4a306398eb3bf2c3ad8f279d44b, arbre 8421f7ec772c412cf4d6126ec0ab1ed2a8678c79, CI push46698274124 tentative2 50/50, commentaire7339386767. CV32E40P upstream b353438ff469c030c89f6804f3b24a2852880e8b. Archive native post-fusion15515885644 SHA256 1a9d8d1ec7d541688a2dd7358bc3c256b4cbfa2520aac1e7440657e6214a882b : inventaire PR95, census PR102, 34 rapports producteurs. Recensement indépendant par ensemble effectué sur cette archive ; SHA256 d'entrée identiques pour les36 rapports frères et digests détail vérifiés lorsqu'ils existent. Référence PR80/PR67, même élaboration, aucun changement RTL officiel. PR136 ALU inchangée. Ne pas additionner des occurrences de deux tops pour une couverture de conception.

## Méthode
Rejouer les 34 producteurs historiques (registre fixe PR96–101,111–125,128,129,133–135,137–144 ; pas PR130/131/132/136), PR95, PR102 sur les mêmes objets AST/index/graphe. Empreinte JSON canonique avant/après chaque producteur et consolidation, SHA256 fichiers avant/après. Aucun cache inter-appel. Archiver les rapports natifs complets, le résiduel, le census et le rapport consolidé ; conserver les types natifs de relation, pas de nouveau graphe. Chaque cellule candidate/refused/not_observed_in_producer ; pour les deux premières, ordinal, digest de ligne, digest du candidat ou raison du refus. Join ID, AST path, source, contexte, propriétaire exacts, statut capture et appartenance résiduelle ; même pour les lignes hors inventaire, dont la partition est enregistrée, sans contrôle de complétude sémantique. Les non-observations ne sont pas des refus.
Inventaire partitionné : 531 flat historiquement supportées,284 récupérations historiques,384 résiduels (1199 capturées). 2612 occurrences du census hors capture, archivées séparément :2594 no_selection_syntax_in_operands,13 selection_gate_missed_syntax (7 avec sélection dans argument d'appel),5 unsupported_target. Census limité à son périmètre, pas toutes les occurrences SystemVerilog, notamment corps d'appel/inactifs hors scope. Les 815 lignes historiquement supportées/récupérées ne sont pas réévaluées.
Destination : recomposer indépendamment coordonnées des déclarations et sélection historiques (logic scalaire/descendante max64 bits/dimension, deux dimensions, bit/range/lane, nested bit+range sur bank32×32 ; enum FS_t et csr_num_e via alias et EnumType exacts de package et base). Vérifier target historique partial, zéro arête y compris liste d'arêtes, zéro constante, type AST exact. Adaptateurs de contrats natifs PR117/118/119/120/121/122–125/140/142/143 ; autres endpoints exacts. PR118 reste expression_relative, aucune cible inventée. Recouvrements de destinations listés par occurrence, pas conflits prouvés ni writers complets.
Co-admissions PR115/118 IDs279..309 : comparer seulement vecteurs locaux zéro de32 positions (PR115 literal_zero et PR118 literal_expression bit32→logic32, state map binaire, même occurrence, mapping LSB-first vers lane). 31×32=992 positions, aucun nouveau candidat, aucun élargissement aux autres valeurs ou X/Z. Désaccord ou forme hors contrat de cette paire échoue ; autres co-admissions restent unresolved_multiple_candidates, zéro candidat uncharacterized, un candidat single_candidate. Accord local ne prouve ni équivalence générale, ni constante permanente.

## Oracle de régression et validation
Oracle d'admission/refus (ID, statut, raison et nombre de lignes hors inventaire par producteur) gelé depuis archive15515885644. JSON canonique compact, clés triées, ensure_ascii=True, allow_nan=False. SHA256 eca9ad39d0b1c83e247f56f7c13bce8f5b98a774a39ec21efa0b23ef19049e76. Oracle structurel et non vérité RTL. En CI, comparaison fraternelle exacte de36 rapports JSON réexécutés avec ceux du même run, après contrôle des SHA256 d'entrée et détail si disponible ; standalone : comparaison fraternelle non demandée, tous les producteurs réexécutés et vérifications structurelles identiques. Aucun nouveau test cocotb ou Z3 spécifique à l'agrégation, campagnes historiques intactes, 50 jobs existants.

| Indicateur | Attendu |
|---|---:|
| Producteurs |34|
| IDs uniques |384|
| Cellules |13056|
| Admissions |415|
| Refus |235|
| Non-observées |12406|
| Single candidate |353|
| Co-admissions avec accord local |31|
| Positions comparées |992|
| Lignes producteurs totales |2140|
| Hors inventaire |1490|
| Positions de destination avec multiplicité |6583|
| Coordonnées distinctes |6119|
| Coordonnées recouvertes |94|
| Occurrences census / capturées |3811/1199|
| Flat inchangé |1199/531/668/2842|

77 tests ciblés, 3389 suite attendus. Budgets40 rapports,20000 lignes cumulées,16 Mio par rapport,32768 positions destination. Mesures CPU/RSS couplées non réalisées (PR123-PERF-OBS-01 et PR145-PERF-OBS-01). Détail sauvegardé avant assertions d'oracle. Aucun résultat de validation acquis avant exécution sur le SHA publié. 
## Limites et suites
384/384 = inventaire PR95 du cœur, pas totalité du design ni couverture comportementale, influence, causalité, timing, CDC, priorité, reachability, exhaustivité writers, X/Z ou équivalence RTL originale. Aucune promotion historique, aucun nouveau fait CLI/MCP, aucune preuve globale. Toutes dettes historiques et roadmap A–K conservées ; suite : frontières et jointures de faits, omissions walker, hiérarchie, temporalité, preuves élargies, CPU/ISA, généralisation hors CV32E40P et évaluation comparative IA.
