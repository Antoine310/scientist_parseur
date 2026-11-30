# PR133 — Multiplexeurs locaux de mots pilotés par enums

## Base, inventaire et objectif
#132 fusionnée sur aedc00a3b6ed0c915a92ac2007415e1e97a0d146, arbre 85fba8955158528cb0fc7b0e4922253f2dcc62f1, CI push 46421557989 50/50, clôture 7279044454. Union PR95 recalculée ALU90/98, cœur352/384. Les 40 résidus sont :
- ALU : 25,28,29,30,32,33,66,401.
- Cœur : 3,8,16,103,104,105,184,313,319,321,347,350,351,352,354,355,388,723,804,843,860,862,866,869,902,903,913,914,1041,1042,1043,1159.

Trois formes compatibles observées dans les AST de référence PR80 archivés post-PR132, sources officielles CV32E40P épinglées au commit b353438ff469c030c89f6804f3b24a2852880e8b. Aucun RTL officiel modifié.
| Famille | RTL | ALU ID | Cœur ID | Coordonnées par occurrence |
|---|---|---|---|---|
| enum_then_scalar_concat | alu.sv ligne106 adder_op_a |25|347|96 paires sur3 branches|
| enum_zero_prefix_mux | alu.sv ligne181 adder_round_value |28|350|31 paires,33 zéros locaux|
| enum_word_or_replicated_bit | alu.sv ligne816 bextins_and |66|388|64 paires sur2 branches|
| enum_zero_prefix_mux | mult.sv ligne99 short_round |—|843|31 paires,33 zéros locaux|

Encodages indépendamment lus dans les déclarations AST : ALU_ABS20, ALU_ADDR/SUBR/ADDUR/SUBUR28/29/30/31, ALU_BINS42 (7 bits), MUL_IR3 (3 bits). Adder : ABS sélectionne operand_a_neg, sinon is_subrot_i sélectionne {operand_b_i[15:0],operand_a_i[31:16]} ou operand_a_i. Arrondis : préfixe 0 et tranche [31:1] si garde, sinon zéro local. BINS : operand_c_i ou réplication 32 fois extract_sign. Ces résultats sont locaux, pas des relations intercycle.

## Contrat
Producteur séparé enum_word_mux_candidates.py réutilise _Preparation, résolution exacte de symbole/type/alias/EnumValue, enum_table, vérification des initialisateurs et éventuelles constantes sérialisées, endpoint et bornes de sélections existants. Égalité ou OR borné de quatre comparaisons exactes sur même signal enum, codes uniques, entier non signé de largeur <=8. Garde binaire couvrant toutes les valeurs encodables, sans prétendre qu'une valeur est atteignable. Pas de conversion implicite non prouvée, pas de motif conditionnel, pas de comparaisons génériques, pas de branche dynamique non supportée, pas de X/Z. Portée continuous, assignation simple entière logic[31:0], sans NBA/timing/op composé. Famille nested accepte seulement le découpage précis de deux demi-mots avec la tranche de A en bas, garde scalaire distincte, A repris en branche false. Famille zéro accepte exclusivement 1'b0 + range31:1 et '0 contextualisé. Famille réplication accepte exactement 32 répétitions d'un scalaire. Pas d'auto-dépendance ni recouvrement garde/destination. Les branches restent distinctes par prédicat local, valeurs et paires séparées, aucune fusion en arête inconditionnelle. Le total de paires compte les positions dans chaque branche (pas un nombre d'arêtes uniques ni un taux de couverture). Les bits de contrôle sont portés par les gardes, non comptés comme paires de données. Validation historique de cible/capture/replay et partial zéro arête obligatoire. Budgets: 2000 racines,32768 coordonnées,4 comparaisons, profondeur4. Dépassement = erreur, pas refus caché. Aucune promotion historique, aucun ajout de nouvelle vue MCP pour cette famille à ce stade. Pas de preuve de permanence, faisabilité globale, causalité, priorité de writers, latence, équivalence RTL complète.

## Validation attendue
30 tests ciblés, 2780 suite locale, extraction slang fixture et références ALU/core fraîches, contrôle des ensembles exacts d'IDs, paires et zéros par branche, partition exhaustive des gardes binaires y compris valeurs enum non déclarées. Fixture4 candidats/222 paires/66 zéros locaux, simulation Verilator/cocotb8192 vecteurs/32768 checks, oracle arithmétique indépendant. ALU3 nouveaux IDs/191 paires/33 zéros, cœur4 nouveaux IDs/222 paires/66 zéros, sans double comptage avec producteurs antérieurs. 12 modèles SMT-LIB Z3 (8 UNSAT,4 SAT avec témoins de mutants de modèles) : modèles indépendants, non équivalence RTL. Périmètre du mutant : modèles SMT, pas de mutation RTL officielle. Empreintes des trois entrées avant/après, flat ALU479/254/225/477, cœur1199/531/668/2842 inchangés. Tous les jobs historiques préservés.
Si validation complète : union indicative93/98 ALU et356/384 cœur. Restants ALU29,30,32,33,401 ; cœur3,8,16,103,104,105,184,313,319,321,351,352,354,355,723,804,860,862,866,869,902,903,913,914,1041,1042,1043,1159. Résultats PR133 non acquis à la rédaction.
Les autres résiduels, audit consolidé PR95, vues CLI/MCP supplémentaires et jointures multi-sauts typées, PR123-PERF-OBS-01, includes transitifs, InstanceArray, X/Z, priorité/temps/hiérarchie, CPU et évaluation comparative IA restent ouverts.
