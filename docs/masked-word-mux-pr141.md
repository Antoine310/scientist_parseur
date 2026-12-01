# PR141 — Mux de mot masqué et copie signée locale

Base #140 clôturée : main 8f1a7db0f40ce5a0603d258a4e8fddaa8f6da932, CI push46654546633 50/50, commentaire7312734915. Archive native15492173508, AST/index/graphe PR80 et capture PR102, CV32E40P épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Une racine cœur ID804, ALU zéro, owner cv32e40p_core.ex_stage_i.mult_i, fichier cv32e40p_mult.sv ligne303. Cible accumulator logic[31:0]. Affectation continue :
```systemverilog
assign accumulator = is_clpx_i ? (dot_short_op_b_ext & {32{~clpx_img_i}}) : $signed(dot_op_c_i);
```
| is_clpx_i | clpx_img_i | Valeur locale |
|---:|---:|---|
|0|0|dot_op_c_i|
|0|1|dot_op_c_i|
|1|0|dot_short_op_b_ext|
|1|1|0|

Contrat borné : forme exacte, 5 identités distinctes, types logic[31:0] et logic, réplication32, inversion BitwiseNot et BinaryAnd, appel $signed signé32 puis Conversion unsigned32 sans changement de largeur. Aucun tag runtime. _Preparation, whole, fixed_literal et concat réutilisés ; capture/replay exacts, cible whole, historique flat partial/0 arête/0 constante, reason partial_bit_access et unsupported_rhs_ConditionalOp. 3 branches, 4 valuations binaires, 64 paires positionnelles conditionnelles (32 par branche de copie), 32 valeurs locales nulles uniquement sous garde, 2 coordonnées de contrôle séparées. Pas de paire de contrôle assimilée à une copie, pas de constante permanente. Budget2000 racines,32768 coordonnées+valuations, erreur au dépassement. Aucun changement de graphe, CLI/MCP ou RTL officiel. Pas de preuve de multiplication, influence globale, reachability, priorité, timing, X/Z ou équivalence RTL originale.

Validation attendue : 47 tests ciblés (4 positifs,36 refus,7 audit),3086 suite. Fixture et cœur chacun1 candidat/64 paires/32 valeurs locales/4 valuations/2 coordonnées de contrôle, zéro refus ; ALU0. Oracle indépendant des déclarations et coordonnées ; reconstruction des 17424 combinaisons par corpus positif (4 gardes x66 mots x66 mots), 17424 contrôles cocotb, Z3 8 (4 UNSAT/4 SAT modèles mutants : inversion garde, inversion masque, masque omis, bit signe incorrect). Empreintes avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés. Cible conditionnelle98/98 ALU et376/384 cœur, restants3,8,16,184,313,319,321,1159. Dettes consolidation cœur, temporalité, jointures, X/Z, includes/identités/omissions, CLI/MCP, PR140-SELECTOR-RECOVERY-01, PR123-PERF-OBS-01, CPU/ISA et évaluation IA conservées. Aucun résultat acquis sur head publié avant validation.
