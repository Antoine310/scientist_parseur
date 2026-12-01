# PR142 — Quatre familles CSR locales

Base #141 clôturée : main a40ff705ecca80d5b1b07d5213856f849e75adfd, CI push46662461434 50/50, commentaire7313766846. Archive native15494259128, AST/index/graphe PR80 et capture PR102, CV32E40P épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Recensement indépendant par forme : 4 racines cœur, ALU0. Stratégie multifamille approuvée : quatre contrats isolés dans un module, une seule préparation read-only et une campagne locale/CI complète, sans modification de producteurs historiques.

| ID | Owner | Ligne | Famille | Paires | Valeurs locales | Choix/valuations | Contrôles |
|---:|---|---:|---|---:|---:|---:|---:|
|3|cs_registers_i|467|status_concat|7|25|0|0|
|8|cs_registers_i|571|counter_high_word|1024|0|32|5|
|16|cs_registers_i|597|privilege_zero_mux|0|32|0|0|
|321|cv32e40p_core|1057|csr_enum_cast_mux|12|12|2|1|

Trois premières : cv32e40p_cs_registers.sv, AlwaysComb blocking, même cible csr_rdata_int, distinctes occurrences case (1,62,1 labels), pas de composition, priorité ou valeur finale. 321 : cv32e40p_core.sv, continuous csr_addr_int. Exact capture/replay et résiduel, whole, flat partial/0 arête/0 constante, reason partial_bit_access. Raisons access unsupported_rhs_ConditionalOp (3/8/16) et conversion_width_unproven_or_changed (321). Contrôle syntaxique des ancêtres de processus et historique des guards, sans faisabilité.

## Contrats séparés
- 3 : concat13 opérandes. FPU=0 et ZFINX=0 établis par chaînes de paramètres ports à travers parent immédiat ; égalités FPU==1 et ZFINX==0, AND faux, deux copies du prédicat exact. ZFINX peut ne pas avoir de tag sur une référence : identité et déclaration corroborées, aucun résultat déduit d'un tag seul. SD et FS sélectionnent zéro, la comparaison inactive FS_DIRTY=3 et FS_OFF=0 sont vérifiées par l'enum 2 bits exact. Struct Status_t (7 bits), réutilisation PR79 fields/observed_members : offsets (0→17,1→11,2→12,3→7,4→4,5→3,6→0). Limite PR79 : liaison conditionnelle aux métadonnées type sérialisé et tokens de membre observés, pas de déclaration d'adresse indépendante du champ. 25 zéros locaux. Pas de paire FS active ni constante permanente.
- 8 : package localparam signé32 MHPMCOUNTER_WIDTH=64, initializer direct et tag corroborés ; égalité64, sélection du mot haut 63:32 de logic[31:0][63:0], indice csr_addr_i[4:0] de l'alias enum12. 32 choix disjoints, chacun32 paires, 5 coordonnées de contrôle. Alternative zéro inactive. Pas d'état de compteur ni de preuve d'adresse légale.
- 16 : COREV_PULP=0 via chaîne paramètres ports, LogicalNot vrai, conversion de littéral 32'd0, 32 zéros locaux ; alternative inactive concat30 zéros et enum2 PrivLvl_t exact. Aucune paire active.
- 321 : conversion statique de mux logic[11:0] vers alias csr_num_e, base logic[11:0], 215 membres réels (fixture4). Inventaire 12 bits séparé de PR117, initializer direct exact, tags et valeurs corroborés, aucun doublon. Le cast préserve les positions pour 4096 encodages binaires, y compris les 3881 non déclarés dans le corpus réel. Garde scalaire : 0 → zéro, 1 → alu_operand_b_ex[11:0]. 12 paires conditionnelles,12 valeurs locales sous garde,1 coordonnée de contrôle.

Budgets2000 racines,32768 paires+valeurs+choix+contrôles,256 membres enum, inventaires et parcours historiques bornés. Aucun élargissement de PR117/122/125/128/137/139, aucune modification RTL officiel, aucun graphe promu, aucune CLI/MCP nouvelle. Pas de X/Z, priorité, timing, influence fonctionnelle, accessibilité/autorisation CSR, reachability, état de compteur, exhaustivité writers ou équivalence RTL originale.

## Validation prévue
71 tests ciblés,3157 suite ; chaque corpus positif (fixture/cœur)4 racines/4 admis/0 refus/1043 paires/69 valeurs/34 choix/6 contrôles, ALU0. Oracle indépendant par famille :512 status (128 états struct×4 FS),2112 compteur (32 choix×66 mots),4 privilege,16384 cast (2 gardes×4096 encodages×2 mots hauts), total19012 reconstructions par corpus positif. Cocotb : quatre tests distincts, mêmes 19012 contrôles. SMT-LIB : 45 requêtes (38 UNSAT dont32 lanes,7 SAT : mauvais mpp, fuite FS, mauvais demi-mot, mauvaise lane, fuite privilège, mauvais range, garde omise). Modèles mutants, pas RTL officiel. Empreintes avant/après, flat ALU479/254/225/477 et cœur1199/531/668/2842 inchangés. Tous jobs historiques préservés.
Cible conditionnelle ALU98/98, cœur380/384. Restants184,313,319,1159. Dettes consolidation cœur, PR140-SELECTOR-RECOVERY-01, PR123-PERF-OBS-01, inclusions, identités/omissions, temporalité, jointures, X/Z, CLI/MCP, CPU/ISA et évaluation IA conservées. Aucun résultat acquis avant validation.

Correction historique #143 : prévision initiale72/3158 erronée (4+24+10+10+6+10+7=71), validation #142 réelle71/3157. Warning pytest zip remplacé par tuple(zip(...)) dans #143 (revalidation requise). WIDTHTRUNC de !COREV_PULP conservé, forme fidèle au RTL. Certification7314787326, clôture7315338917.
