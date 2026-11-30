# PR137 — Lecture locale de deux banques packed

## Périmètre observé

Référence CV32E40P épinglée b353438ff469c030c89f6804f3b24a2852880e8b. AST réels de la CI PR136 (15389571040) : trois occurrences de la forme ciblée dans le cœur, aucune dans l'ALU. Owner cv32e40p_core.id_stage_i.register_file_i, cv32e40p_register_file_ff.sv lignes89–91. Les trois cibles historiques sont partial, zéro arête, aucune constante, sélection whole. Le canal mux_dependencies les refuse pour dynamic_or_unproven_index.

| ID cœur | Cible | Adresse |
|---|---|---|
|1041|rdata_a_o|raddr_a_i|
|1042|rdata_b_o|raddr_b_i|
|1043|rdata_c_o|raddr_c_i|

Exemple :
```systemverilog
assign rdata_a_o = raddr_a_i[5] ? mem_fp[raddr_a_i[4:0]] : mem[raddr_a_i[4:0]];
```

Déclarations exactes : mem et mem_fp logic[31:0][31:0], adresses logic[5:0], résultats logic[31:0]. Paramètres de l'instance épinglée ADDR_WIDTH=6, DATA_WIDTH=32, FPU=0, ZFINX=0, NUM_WORDS=32, NUM_FP_WORDS=32, NUM_TOT_WORDS=32. Le runner vérifie ces sept valeurs dans le body AST commun des trois racines, non à partir du nom des signaux. Les deux banques sont présentes dans l'expression même avec FPU=0. L'admission décrit la relation locale pour des valeurs binaires hypothétiques; elle ne suppose ni alimentation de mem_fp, ni initialisation, ni reachability des adresses hautes, ni configuration FPU activée.

## Contrat producteur

Dispatch sur la forme syntaxique ConditionalOp entre deux ElementSelect dont au moins une base a la forme packed ciblée. Admission stricte : affectation continue simple, résultat whole 32 bits, garde ElementSelect sur bit5 d'une adresse entière 6 bits, deux sélections dynamiques de mots32 dans banques exactement déclarées logic[31:0][31:0]. Le sélecteur de chaque banque doit être un RangeSelect Simple [4:0] de cette même adresse, symbole et identité résolus, types et bornes littérales corroborés. Cible, adresse et deux banques distinctes; aucun tag runtime, NBA, timing ou opérateur composé. Pas de reconnaissance par nom de module ou d'ID. _Preparation, resolve_exact, whole, fixed_literal et layouts existants réutilisés. Capture/replay exact et historique partial zéro arête/constante nécessaires.

64 choix explicites indexés par adresse (bit5 garde, bits4:0 numéro de mot, coordonnées externes [0]..[31]), table commune de copie des 32 positions internes, 6 coordonnées de contrôle séparées. La représentation compressée ne déclare ni 2048 arêtes inconditionnelles, ni influence réalisable globale : 2048 paires de données conditionnelles par port comptées avec multiplicité des choix. Pas d'adresse binaire hors domaine, aucune hypothèse de valeur de banque, aucune inférence de registre zéro, aucune composition automatique avec PR130 (écriture), aucune garantie de cycle ou de lecture simultanée avec écriture. Les choix des trois ports sont indépendants en tant qu'adresses locales. Pas de X/Z, priorité globale, preuve d'équivalence du banc complet ni support général des mux packed.

Budgets : 2000 racines, 4096 choix, 131072 paires implicites, erreur au dépassement. Rapports séparés, refus explicites, aucune promotion historique ni nouvelle vue MCP.

## Validation prévue

38 tests ciblés, 2933 suite. Fixture reproduisant les trois lectures avec deux banques d'entrée arbitraires. Fixture et cœur : 3 candidats, 192 choix, 6144 paires de données conditionnelles, 18 coordonnées de contrôle, 0 refus chacun; ALU zéro racine. Oracle indépendant vérifie tous les choix, coordonnées exactes, 66 patterns sur 64 adresses par port (12672 reconstructions par cas). Simulation cocotb/Verilator : 4224 vecteurs, 12672 checks, trois permutations d'adresse pour exercer les ports, walking ones/zeros et deux patterns distinctifs des 64 mots. Pas de simulation du contenu non initialisé du RTL officiel. Formal Z3 CLI : 68 requêtes QF_BV sur deux banques symboliques de 1024 bits, 64 UNSAT par adresse (décalage dynamique vs extraction statique), 4 SAT avec témoins (banques inversées, bit de lane inversé, garde ignorée, mapping bit intérieur décalé circulairement). Mutants de modèles, pas de mutation du RTL officiel.

Trois cas frais, SHA256 des fichiers d'entrée avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés (50). Aucun résultat PR137 acquis avant exécution sur le SHA publié.

Objectif conditionnel : union historique ALU98/98 (audit consolidé PR136), cœur364/384, 20 restants : 3,8,16,103,104,105,184,313,319,321,804,860,862,866,869,902,903,913,914,1159. Pas de couverture globale. Audit consolidé cœur, PR123-PERF-OBS-01, includes transitifs, InstanceArray, X/Z, omissions, frontières CLI/MCP et jointures typées, temporalité, hiérarchie, CPU/ISA, évaluation comparative IA et exhaustivité des writers restent ouverts.
