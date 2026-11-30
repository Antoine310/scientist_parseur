# PR134 — Compositions locales et bornes $high

## Base et périmètre
#133 fusionnée sur 793aa18acf6aa8d641a13b155e91274977aa6080, arbre 627f9f9633dbc6d5caf46347315446e423e41746, CI push 46427240445 50/50, clôture 7279841360. Union PR95 recalculée ALU93/98, cœur356/384. Résiduels ALU29,30,32,33,401 ; cœur3,8,16,103,104,105,184,313,319,321,351,352,354,355,723,804,860,862,866,869,902,903,913,914,1041,1042,1043,1159.

AST ALU et cœur des références archivées PR133 : quatre racines exactes de ces formes par design, toutes continuous, cv32e40p_alu_div.sv, upstream épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Owners cv32e40p_alu.alu_div_i et cv32e40p_core.ex_stage_i.alu_i.alu_div_i. Aucun RTL officiel modifié.
| Ligne | Cible | ID ALU | ID cœur | Périmètre |
|---|---|---|---|---|
|84|PmSel_S|30|352|4 coordonnées scalaires,16 valuations|
|90|BMux_D|29|351|2 branches,64 paires de données|
|183|ResInv_SN|32|354|7 coordonnées scalaires,128 valuations|
|189|ResReg_DN|33|355|3 branches,64 paires,32 zéros locaux|

Expressions observées : PmSel_S = LoadEn_S & ~(OpCode_SI[0] & (OpA_DI[$high(OpA_DI)] ^ OpBSign_SI)); BMux_D = LoadEn_S ? OpB_DI : {CompInv_SP,BReg_DP[$high(BReg_DP):1]}; ResInv_SN = LoadEn_S ? ((~OpBIsZero_SI | OpCode_SI[1]) & OpCode_SI[0] & (OpA_DI[$high(OpA_DI)] ^ OpBSign_SI)) : ResInv_SP; ResReg_DN = LoadEn_S ? '0 : (ResRegEn_S ? {ABComp_S,ResReg_DP[$high(ResReg_DP):1]} : ResReg_DP).

## Contrat
Dispatch syntaxique borné aux quatre formes observées, aucune admission par nom de signal, ligne ou ID. Réutiliser _Preparation, resolve_exact, whole et fixed_literal. L'appel $high doit avoir exactement un argument NamedValue du même symbole et de la même déclaration logic[31:0] que la base sélectionnée, type de résultat integer et domaine d'indice unique. Valeur calculée depuis les coordonnées déclarées, égalité avec le tag constant obligatoire; un tag seul ne prouve rien. Pas de modification de l'AST, pas de généralisation à $low, dimensions supplémentaires, tableaux, bornes dynamiques ou types autres. Sélection MSB sur mot32 et [31:1] seulement, bits opcode de logic[1:0] à indices littéraux. Continuous simple, type exact, sans NBA/timing/op composé ni auto-référence. Pas de répétition des coordonnées scalaires.

Scalaires : expression logique locale NOT/AND/OR/XOR et mux à forme précise; table exhaustive de 16 ou128 valuations ordonnées, paire logique si un témoin binaire de changement de la coordonnée seule existe dans la table. Chaque témoin est conservé; pas une preuve d'influence réalisable au niveau design. Mots : paires de position séparées par prédicat local et branche, garde explicite; branch zero contient32 zéros, previous est la copie de ResReg_DP, aucun hold intercycle ni événement inféré. La paire de données est comptée par branche, pas une arête historique distincte. Les coordonnées des gardes ne sont pas incluses dans le nombre de paires de données. Validation des identités du capture/replay et partial zéro arête sans constantes historiques. Budgets:2000 racines,32768 paires+valeurs,4096 valuations, profondeur8; erreur au dépassement, pas d'acceptation partielle silencieuse. Les limites binaires ne prouvent pas X/Z, priorité globale, timing, permanences, reachability, équivalence RTL ni causalité globale. Aucune promotion historique, nouvelle vue CLI/MCP reportée.

## Validation attendue
39 tests ciblés,2819 suite. Fixture reproduisant les quatre expressions, oracles indépendants booléens et arithmétiques, simulation4096 vecteurs/16384 checks (128 valuations scalaires et32 variations de mots), 12 requêtes Z3 modèles (8 UNSAT,4 SAT avec témoins de mutants modèles : XOR remplacé par AND, garde zéro omise, mauvaise tranche, priorité load/en inversée). Aucun mutant du RTL officiel. Trois cas frais fixture/ALU/core, chacun4 racines/4 candidats/0 refus,139 paires (11 logiques +128 conditionnelles),32 zéros,144 valuations,4 preuves de bornes. Oracles d'ensembles d'IDs, coordonnées, témoins, partition des branches, hashes avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés.
Si validation complète : union indicative97/98 ALU et360/384 cœur. Restants ALU401 ; cœur3,8,16,103,104,105,184,313,319,321,723,804,860,862,866,869,902,903,913,914,1041,1042,1043,1159. Aucun résultat #134 acquis avant exécution. Les dettes restantes (audit consolidé PR95, X/Z, InstanceArray, includes transitifs, PR123-PERF-OBS-01, vues CLI/MCP, jointures coordonnées/événements, temps, hiérarchie, CPU/ISA et évaluation comparative IA) sont maintenues.
