# PR138 — Projection scalaire locale en contexte AlwaysComb partiel

## Périmètre observé

AST et rapports PR137, archive CI 15391756931, CV32E40P épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Owner cv32e40p_core.id_stage_i.decoder_i, fichier cv32e40p_decoder.sv. Neuf racines AlwaysComb de la forme scalaire=mot32[index littéral] dans le cœur, aucune dans l'ALU. Cinq sont déjà supportées par le flat historique (IDs900,901,910,911,915), quatre appartiennent à l'inventaire résiduel PR95, partial zéro arête/constante, target whole, raison unsupported_procedural_context. Les quatre RHS sont instr_rdata_i[14] de type logic, assignation blocking simple.

| ID cœur | Ligne | Cible | Ancêtres de contrôle | Sites whole observés pour la cible |
|---|---:|---|---:|---:|
|902|700|fpu_op_mod|7|17|
|903|828|fpu_op_mod|6|17|
|913|591|scalar_replication_c_o|6|3|
|914|602|scalar_replication_c_o|6|3|

Les quatre sont dans le même AlwaysComb : case Normal (ligne293), quatre Conditional (lignes517,521,522,530, branches false/true/false/true), case Inside ligne582 (items9,19,0,1 respectivement), et pour902 un case Inside supplémentaire ligne668, item2. Le walker historique marque les case Inside unsupported_guard. Aucun jugement de vérité, exclusivité ou faisabilité de ces gardes. Les 17 sites directs fpu_op_mod incluent les IDs900/901 et deux candidats; les 3 sites scalar_replication_c_o incluent une valeur par défaut et deux candidats. Les sites sans ID historique restent visibles. Ce sont des occurrences distinctes, pas des writers simultanés ou un inventaire exhaustif du processus/design.

## Contrat producteur

Dispatch strict par forme et contexte, sans nom de signal ni ID codé en dur. Whole logic scalaire, RHS ElementSelect de type logic, base NamedValue logic[31:0], index int littéral défini dans [0,31] corroboré, identité de symbole et déclaration exactes via whole et resolve_exact; pas de runtime constant, NBA, timing, op composé ou auto-référence. Admission uniquement pour capture historique résiduelle partielle en raison du contexte procédural, zéro arête/constante, whole. Réutiliser _Preparation pour replay exact, sans modification du graphe. Les cinq lignes historiques déjà supportées sont refusées explicitement outside_historical_residual_inventory, pas des erreurs de modèle.

Conserver le process_ast_path et les ancêtres de contrôle exacts, dans l'ordre externe/interne, Conditional et Case Normal/Inside avec pointeurs vers expressions/labels et indice d'item. Au moins un Case Inside; refuser les autres ancêtres opaques et les branches non reconnues. Ces reçus sont syntaxiques; les guards historiques sont conservés sans réparation ou interprétation. Conserver les sites observés dans le census actif dont le LHS NamedValue résout exactement à la même cible; ne pas prétendre avoir traité LHS composés, appels, tâches, aliases, sites omis, timing, priorités et autres writers. La paire statement_local_copy et la table 0→0/1→1 concernent l'instant d'évaluation de cette affectation, pas la valeur finale. Une affectation ultérieure peut l'écraser. Pas de valeur permanente, reachability, influence globale, X/Z ou équivalence RTL du décodeur.

Budgets: 2000 racines, profondeur de chemin128,20000 sites whole observés, erreur explicite au dépassement. Rapports séparés, pas de promotion historique, pas de nouvelle vue MCP.

## Validation prévue

36 tests ciblés,2969 suite. Fixture reproduisant quatre copies dans case inside, garde enable et override final pour démontrer la différence entre RHS local et sortie finale. Deux cibles, 4 sites fpu (dont défaut et override), 3 sites scalaire. Fixture4 candidats/0 refus; ALU0 racine; cœur9 racines,4 candidats,5 refus hors résiduel. Une paire locale et deux lignes binaires par candidat. Oracle indépendant : identités, lignes, coordonnées, chemins de contrôle (reconstruction par préfixes), sites whole observés (marche séparée du processus), guards historiques exacts, comparaison de la table locale. Simulation cocotb/Verilator fixture2112 vecteurs/4224 checks (32 combinaisons mode/enable/override x66 mots), oracle arithmétique et booléen indépendant. Formal Z3 CLI8 requêtes (4 UNSAT/4 SAT) : 2 propriétés de projection locale,2 propriétés du modèle de fixture, mutants mauvais bit, omission enable, mode erroné, priorité d'override erronée. Mutants de modèles, pas de RTL officiel; aucune preuve d'équivalence du processus réel.

Trois cas frais, empreintes avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés (50). Aucun résultat PR138 acquis avant exécution sur le SHA publié.

Objectif conditionnel : union historique ALU98/98 (consolidation PR136), cœur368/384, 16 restants : 3,8,16,103,104,105,184,313,319,321,804,860,862,866,869,1159. Audit consolidé cœur, contrôle des gardes et exhaustivité des writers, jointure lecture/écriture PR130/137, PR123-PERF-OBS-01, includes transitifs, InstanceArray, X/Z, omissions, frontières CLI/MCP et jointures typées, temporalité, hiérarchie, CPU/ISA et évaluation comparative IA restent ouverts.
