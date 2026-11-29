# RTLPrep — Feuille de route révisée après #125

Réorganisation approuvée avant #126, numéros indicatifs. La [roadmap après #95](roadmap-after-pr95.md), la [roadmap historique](roadmap.md), le [backlog](rtlprep-backlog.md) et l'historique CI restent intacts et normatifs pour les dettes. Aucun abandon de dette. #125 fusion7227f0e67aaac601089da9fec954ab6413faf988, CI PR46189005754/main46198536547 50/50,2503 tests,102400 checks,106 Z3 modèle, union indicative87/98 ALU et340/384 core, audit consolidé nécessaire. 100% résidus historiques maintenu, pas de couverture universelle SV.

| Axe | Chantiers |
|---|---|
| A P0 Fiabilité | #126 identité flow, omissions ; #127 instances generate/provenance/includes transitifs ; #128 partage préparation audits avec références différentielles et familles compatibles ; #129 vues CLI/MCP et frontières ; #130 cas NBA réel de bout en bout. |
| B P0 Complétude | 11 ALU/44 core restants : compositions logique/arithmetic/conversions, mux, tableaux/indices, concat/replication, fonctions/arguments, boucles, agrégats/structures/unions/champs, casez/casex/inside, X/Z, omissions hors flat et audit consolidé. |
| C P0/P1 Connaissances | Identité d'élaboration et d'occurrence, faits typés, provenance, hypothèses et refus, lecture séparée sans promotion du graphe historique ; réutiliser producteurs existants, IR seulement si bénéfice démontré. |
| D P1 Temps/hiérarchie | Ports, registres, NBA/blocking, priorités, reset/enable/hold, événements, intercycles, pipeline, stall/flush, frontières CDC, pas de latence inventée. |
| E P1 CPU | Banc complet, mémoires, boot, ISA, branches, load/store, CSR/exceptions/interruptions, multicycle, oracle ISA indépendant. |
| F P1 Confrontation | VCD/FST, liaisons exactes, événements, témoins d'influence, génération de propriétés confrontées au RTL réel, SBY/EQY/Z3, contre-exemples et limites. |
| G P1 Généralisation | CV32E40P variantes, verilog-axis, wbuart32, CVA6, OpenTitan, corpus indépendant tenu à l'écart et configurations épinglées. |
| H P1 MCP | Vues locales typées, profondeur/pagination/refus explicites, navigation à la demande, lecture seule, mode strict vs exploratoire explicitement distinct à étudier. |
| I P1 Évaluation IA | RTL brut, recherche textuelle, index/AST, flux, faits sémantiques, dynamique/formel ; extraits identiques et budgets comparables, ablations, oracles gelés indépendants, exactitude, citations, abstention, erreurs causales, tokens/coût/latence. HDLxGraph arXiv:2505.15701, RepoGraph 2410.14684, CodexGraph 2408.03910 : pistes, pas preuve RTLPrep. |
| J P1 Applications | Sécurité (non-interférence, privilèges, verrouillage, états interdits), GhostGate, HOST selon exigences officielles ; MJOLNIR P3 différé. |
| K Publication | Documentation et guides, reproductibilité, archive historique intégrale, API/schémas, limites, thèse. |

Axes progressent alternativement ; une seule PR ouverte, aucune fusion sans accord. Regrouper plusieurs fonctions par contrat de validation lorsque cohérent ; commits et oracles identifiables. Contrôles ciblés pour itération, campagne intégrale avant/après fusion. Optimisation CPU/mémoire P2 selon mesures contrôlées, PR123-PERF-OBS-01 ouverte. Aucun gain promis sans mesure. Fragments SV avec oracle indépendant d'arêtes attendues/interdites et comparaison au graphe, puis simulation/formel selon pertinence ; future génération combinatoire déterministe et corpus réel complémentaires. Réutiliser audits de capture et résolveurs avant nouvelle IR ; conserver référence indépendante. Ne jamais masquer un défaut interne par un refus exploratoire. Distinguer relation structurelle, position, transformation, garde/priorité, observation, preuve et inconnu. Toutes phases A–H anciennes préservées dans ces axes et toutes dettes permanentes restent au registre.


## Après #126 — continuité scientifique
#126 fusionnée et validée50/50 sur main, #127 traite les chemins générés nommés. Les arrays et includes transitifs restent explicitement ouverts. Aucun changement de l'objectif100% résiduels ALU98/core384, actuellement87/340 caractérisés. Après cette correction, revenir à la mutualisation (#128) et aux familles statiques compatibles, sans transformer la phase fiabilisation en refonte générale. [Périmètre #127](generate-instance-pr127.md).


#128 : clôture #127 vérifiée (main46288020555 50/50, commentaire7260059280). Retour à l'axe B en parallèle du partage de préparation (A), deux familles de contrôles scalaires bornés, huit IDs cœur visés (348/384 conditionnel), ALU87/98 inchangé. Oracles de fragments et validation binaire, pas de promotion. [Périmètre #128](scalar-control-pr128.md). #129 CLI/MCP et #130 NBA réel indicatifs ; toutes dettes et objectifs de complétude préservés.
