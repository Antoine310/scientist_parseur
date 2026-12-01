# PR139 — Mux local de constantes de package à préfixe zéro

Base PR138 clôturée: main 03d62d691da666188dc06eed169033ad85b37b92, CI push46454322636 50/50, commentaire7307135159. Archive native15397121538, AST/index/graphe PR80 et capture PR102. CV32E40P épinglé b353438ff469c030c89f6804f3b24a2852880e8b. Quatre racines cœur, aucune ALU: controller_i, cv32e40p_controller.sv, cible csr_cause_o logic[5:0].

| ID | Ligne | Garde | Valeurs locales par encodage | Ancêtres |
|---|---:|---|---|---:|
|860|1237|data_we_ex_i|5,7|2|
|862|459|data_we_ex_i|5,7|3|
|866|917|data_we_ex_i|5,7|2|
|869|941|current_priv_lvl_i == PRIV_LVL_U|8,11,11,11|5|

Package cv32e40p_pkg, paramètres locaux logic[4:0] LOAD_FAULT5, STORE_FAULT7, ECALL_UMODE8, ECALL_MMODE11, déclarations lignes719–722. Encodage U=0, domaine binaire deux bits, aucune affirmation de reachability des autres codes. Préfixe 1'b0, ConditionalOp logic[4:0], blocking AlwaysComb, capture non partielle de contexte, unsupported_rhs_ConditionalOp, target whole, historique flat partial/0 arête/0 constante. Les 12 sites whole observés sont des occurrences, pas un inventaire exhaustif des writers.

Contrat : formes et types stricts, identités exactes, package_bounds/enum_guard/whole/_Preparation et reçus control_path existants. Paramètre local direct de package avec Conversion d'un littéral bit[4:0], déclaration et tags corroborés, aucun conflit instance/package, aucune recherche par nom. Deux branches de même package. Garde scalaire ou égalité enum 2 bits unique. Table exhaustive des encodages binaires, 6 bits par valuation, préfixe zéro local, aucun lien de données (0 paire), coordonnées de contrôle séparées. Pas d'interprétation des guards procéduraux, pas de valeur finale ni constante permanente. Budget 2000 racines,32768 valeurs+coordonnées,20000 sites observés, profondeur128. Les contrôles PR138 restent inchangés par défaut.

Validation prévue : 33 tests ciblés,3002 suite ; fixture et cœur chacun4 racines/4 admis/0 refus/10 valuations/60 valeurs locales/5 coordonnées de contrôle/0 paire, ALU0. Oracle indépendant des constantes et chemins, marche séparée des sites, table attendue exacte. Fixture avec 3 cas scalaires et 1 enum et override final, 64 vecteurs/64 checks cocotb, Z3 8 (4 UNSAT,4 SAT modèles mutants : branches inversées, mauvais privilège, préfixe erroné, override absent). Pas de mutation du RTL officiel ni preuve d'équivalence du contrôleur. Vérification des hashes d'entrée et flat historique. Aucun résultat acquis avant validation. Cible conditionnelle ALU98/98, cœur372/384, restants 3,8,16,103,104,105,184,313,319,321,804,1159. Dettes consolidation cœur, temporalité, gardes, CLI/MCP, X/Z, includes, identités, omissions, PR123-PERF-OBS-01, CPU/ISA et évaluation IA conservées.
