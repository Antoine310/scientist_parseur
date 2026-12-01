# PR140 — Copies locales NBA de bits indexés dans generate élaboré

Base PR139 clôturée : main 19105660b9a676c331502ddabf86444eb055e360, CI push46623221044 50/50, clôture7308018009. Archive native15473358364, AST/index/graphe PR80 et capture PR102, CV32E40P épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Trois racines cœur et zéro ALU. Owner cv32e40p_core.cs_registers_i, fichier cv32e40p_cs_registers.sv ligne1530. Identités distinctes de déclarations locales inh_gidx dans GenerateBlockArray gen_mcountinhibit, GenerateBlock itération anonyme active, GenerateBlock gen_implemented actif. 
| ID copie | ID reset | Bit |
|---:|---:|---:|
|103|100|0|
|104|101|2|
|105|102|3|

Copies mcountinhibit_n[i] vers mcountinhibit_q[i], logic[31:0] vers logic[31:0] via ElementSelect logic. AlwaysFF Timed EventList posedge clk / negedge rst_n, corps exactement if (!rst_n) NBA 1 (conversion de littéral 32 bits) else NBA copie. 35 sites directs observés de la cible, 6 NBA et29 continus, indices disjoints entre les deux groupes. Reset déjà supporté historiquement, jamais recompté. Copie : explicit_target_lanes, bit_graph_eligible false, flat partial raison unvalidated_ast_positions, zéro arête/constante. Pas de modification RTL officiel.

Contrat : réutiliser _Preparation, whole, scope_constants/evaluate, ancestors. Exactitude du pointeur lexical et symbole de paramètre local integer direct, pas d'ordinal supposé ni réévaluation de boucle. Deux indices égaux, bornés et corroborés. Processus complet strict, événements et reset exacts, deux branches simples, tables binaires de valeur NBA programmée lors d'une activation (reset0 ->1, reset1 -> donnée). Pas de latence garantie, d'exhaustivité writers, de faisabilité globale, de valeur finale hors contexte, de X/Z ni d'équivalence RTL originale. Observation des sites directs par base NamedValue et sélection historique exacte, refus de recouvrement observé sur le bit. Budget 2000 racines,20000 sites, profondeur du walker existant. Aucun changement de producteur historique ni CLI/MCP.

Validation prévue : 34 tests ciblés,3036 suite. Fixture et cœur chacun3 racines/3 admis/0 refus/3 paires/12 valuations, ALU0. Oracle indépendant de chemins, déclarations, coordonnées, sites observés. Fixture avec 3 bits générés et 29 bits continus,66 mots dirigés,268 contrôles incluant reset asynchrone et stabilité hors front actif. 8 requêtes SMT-LIB Z3 (4 UNSAT,4 SAT modèles mutants : mauvais bit, mauvais reset, mauvais masque, mise à jour sans événement). Pas de preuve sur le RTL officiel. Empreintes avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés.
Objectif conditionnel ALU98/98, cœur375/384, restants 3,8,16,184,313,319,321,804,1159. Dettes consolidation cœur, includes, identités et omissions, temporalité, jointures PR130/137, CLI/MCP, X/Z, PR123-PERF-OBS-01, CPU/ISA, évaluation IA conservées. Aucun résultat acquis avant validation.
