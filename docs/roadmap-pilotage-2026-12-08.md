# RTLPrep — Feuille de route de pilotage A–K, après PR244

Version 1.1 — 9 décembre 2026. Clarification de la finalité ; bilan et jalons de la version 1.0 du 8 décembre conservés.

## 0. Objet et règles de lecture

**Complément après #449.** Consulter le [plan des objectifs 8 et 9](roadmap-objectifs-8-9.md)
pour les travaux en cours et les décisions. Le bilan après #244 et les
priorités historiques ci-dessous gardent leur périmètre d'origine.


Ce document complète, sans remplacer, la [roadmap historique](roadmap.md), la [roadmap après PR95](roadmap-after-pr95.md), la [roadmap A–K après PR125](roadmap-after-pr125.md), le [backlog](rtlprep-backlog.md), la [transmission](rtlprep-transmission.md) et l'[historique CI](ci-history.md). Les identifiants de dette, contrats, limites et priorités historiques restent valides. Une priorité nouvelle ne déclassera pas silencieusement une dette P0/P1/P2/P3. Toute évolution de périmètre doit être motivée et approuvée. Le backlog reste le registre exhaustif : les exemples de dettes ci-dessous ne sont pas une liste fermée.

Objectif doctoral : construire un moteur déterministe, générique et reproductible de compréhension du RTL, produisant des connaissances vérifiables pour les agents IA, notamment en cybersécurité matérielle. L'IA consomme les résultats ; elle ne remplace ni l'analyseur, ni l'oracle, ni les preuves. Le graphe est une vue de la connaissance, pas nécessairement son unique représentation. Pas d'IR ou de refonte sans bénéfice mesuré.

### 0.1. Finalité scientifique — clarification du 9 décembre 2026

**Priorité après H20.** [H21 à H28](roadmap-objectifs-8-9.md) remettent la conservation vérifiable au premier plan. La compilation de règles reste un enrichissement distinct.

[H22 et H23](h23-systemverilog.md) distinguent liens au texte, compléments élaborés et contrôles syntaxiques. Le passage à H24 exige un lecteur indépendant sans RTL, avant la mesure de la livraison H25.

**Reprise après H17** · [Huit lots et intensité de réflexion Codex](roadmap-objectifs-8-9.md#huit-lots-après-h17).
Priorité à la réutilisation des connaissances extraites et à la fidélité de
leur livraison. Voir le [rapprochement de la #401 et de H16](apres-h17-affectations.md).

[Objectif 8 — accès, intelligibilité et efficacité de la consultation](objectif-8-consultation.md) prolonge les axes A–K et le protocole RQ1–RQ3.

[Objectif 9 et RQ4 — sélection adaptative des représentations](objectif-9-aiguillage.md). Piste à réexaminer après les résultats de l’objectif 8.


**Précision du 12 décembre 2026** ([directive du 11 révisée](https://github.com/Antoine310/scientist_parseur/pull/304#issuecomment-7625632274)).
Le RTL original reste la référence. L'hypothèse à tester est qu'une représentation déterministe, fidèle et vérifiable facilite le raisonnement sur du matériel inconnu, avec des effets potentiellement différents selon la capacité initiale, la tâche et les ressources. Aucun fournisseur ni niveau de capacité ne reçoit de priorité scientifique. La complétude du moteur sur le périmètre élaboré reste prioritaire.


**RTLPrep vise à transformer le code RTL original en représentations de l'information matérielle potentiellement plus efficaces pour les LLM que la lecture directe du code source.** Le RTL reste la référence de vérité et le point de retour pour toute vérification. Il n'est pas nécessairement la représentation la plus adaptée aux tâches de compréhension et de raisonnement d'un modèle de langage.

La contribution centrale à étudier est donc la préparation et la représentation des connaissances matérielles pour les agents, et non le seul développement d'un analyseur, d'un simulateur, d'un catalogue de preuves ou d'un serveur MCP. Les analyses déterministes, l'élaboration, les simulations, les preuves formelles et la généralisation servent à produire et valider des informations fiables, transférables et utiles. MCP est un canal de consultation, pas une preuve d'efficacité ni une représentation imposée.

- Préserver les identités, types, largeurs, hiérarchie, dépendances, expressions, gardes, priorités, états et relations temporelles, configurations, sources, hypothèses et limites selon les contrats disponibles. Ne jamais présenter une abstraction partielle comme une sémantique complète.
- Étudier plusieurs vues produites automatiquement à partir des mêmes sources et faits : code ciblé, index/AST, relations typées ou graphe, expressions normalisées, règles de transition, JSON structuré, vues textuelles compactes et combinaisons hybrides. La représentation interne et la sérialisation présentée au LLM peuvent être différentes. Ne pas imposer une nouvelle IR, une refonte ou un format unique sans mesurer leur intérêt.
- Sélectionner à la demande les informations pertinentes, permettre la navigation vers les détails et le RTL original ; rendre la troncature, les omissions et les incertitudes explicites. Éviter la simple multiplication des données ou des reçus sans utilité démontrée.
- Évaluer séparément la fidélité de la représentation, la couverture des faits pertinents, les erreurs d'identité/sémantique, la capacité de composition, la taille et le coût de production du contexte ; puis l'effet sur les réponses des LLM (exactitude, raisonnement causal, citations, abstention, hallucinations, tokens, appels d'outils, latence et coût total). Inclure les petits designs pour lesquels une représentation enrichie peut coûter davantage que le RTL brut.
- Isoler expérimentalement l'apport du contenu, de sa structuration, de la sélection du contexte, des preuves et de l'accès MCP : à contenu équivalent, comparer différents formats ; à format comparable, comparer les familles de faits ; à informations et budgets documentés, comparer consultation directe et MCP. Garder la recherche textuelle et le RTL brut comme références pertinentes. Réserver les réponses de l'oracle humain ou ISA à la notation indépendante, sauf condition documentaire explicitement séparée.
- Pilotes de représentation et de consommation LLM possibles dès maintenant, notamment sur les connaissances disponibles et les tâches interprocesseurs. Ne pas attendre la complétude universelle du moteur pour tester l'utilité d'une vue ; ne pas confondre ces pilotes avec une campagne finale sur corpus indépendant gelé.

**Hypothèse à tester :** une représentation structurée, sémantiquement explicite et vérifiable du RTL peut améliorer la compréhension et le raisonnement des LLM sur du matériel inconnu, éventuellement avec moins de contexte ou de ressources. Ce bénéfice n'est pas acquis ; les résultats négatifs sont conservés.

Implication pour le pilotage : pour chaque prochain lot, expliciter en quoi le travail améliore la fidélité, la généricité, la disponibilité, la sélection ou l'efficacité mesurable des représentations destinées aux agents. Les axes A–K, les dettes historiques, les validations CPU, CVA6/Ibex/OpenTitan et les critères de sortie restent inchangés. Cette clarification ne demande ni d'interrompre une PR en cours, ni de modifier les heads déjà publiés, ni de rejouer les validations acquises.

#### Complétude et fidélité sur un périmètre élaboré

La [directive du mainteneur du 10 décembre](https://github.com/Antoine310/scientist_parseur/pull/297#issuecomment-7587603031)
complète la section 0.1. RTLPrep extrait automatiquement
les faits et relations du matériel. Le LLM les interprète
et raisonne à partir de ces informations. Une révision
et une configuration élaborée fixent le périmètre, avec
top, paramètres, macros, dépendances et branches actives.
La généricité se vérifie sur d'autres configurations
et architectures avec les mêmes règles.

La représentation interne vise la complétude sur ce
périmètre. Elle conserve notamment identités, types,
largeurs, expressions, affectations, fonctions et tâches
pertinentes, conversions, conditions, priorités,
connexions, dépendances, états, resets, maintiens et
événements. Les vues destinées aux agents peuvent être
compactes et ciblées. Toute troncature ou absence
pertinente est signalée, avec retour aux détails et au RTL.

Les inventaires de référence confrontent le texte, les
élaborations, l'AST et les résultats du moteur. Leur
dénominateur ne dépend pas des formes que le moteur
accepte. Chaque occurrence reçoit une identité, une
provenance et un état de représentation vérifiables.
La présence, la qualification sémantique ou temporelle,
l'exhaustivité du recensement et le raisonnement du LLM
sont mesurés séparément. Les populations PR102/156/180
restent des références pour leurs périmètres respectifs.
Un second frontend peut révéler des angles morts du
premier lorsque leurs faits sont comparables.

Les oracles, simulations et preuves qualifient les
informations extraites pour les propriétés et domaines
étudiés. Les contrôles négatifs, limites et dettes
restent accessibles. L'évaluation compare aussi le
RTL brut et la recherche textuelle, avec citations,
abstention et coûts. Le premier objectif transversal
est de rendre toute omission explicite, puis de réduire
les résidus par famille.

**Référence intégrée :** main `9a67b7fb15938e166bfd4dec3f7850fe34236bf7`, arbre `531677ce8ad158132815a0bb45b4b181d4e0cefc` ; [certificat de clôture PR244](https://github.com/Antoine310/scientist_parseur/pull/244#issuecomment-7515792085), 77/77 PR168–244 et 9/9 lots clôturés, CI finale 48037252921. Ce nombre mesure l'intégration de contrats, pas l'avancement global de la thèse.

**Pile candidate :** PR245–254, dix brouillons constatés, tête PR254 `ef50145369b0562ecf83a35cfd3991be10ced9df`. Bilan communiqué : 500/500 jobs pré-fusion, contre-audits partiels, non-régression de 176 cas CPU et 42 958 lignes. Les descriptions des dix PR ont été relues ; pas de nouveau contrôle individuel des 500 jobs dans cette mise à jour. La pile n'est pas intégrée ni entièrement certifiée. Distinguer à chaque mise à jour : prévu, réalisé dans un brouillon, CI réussi, audité indépendamment, intégré, clôturé post-fusion.

Échelle qualitative : socle avancé (plusieurs contrats validés, extension ouverte), partiel (fonction présente, périmètre important manquant), pilote (expériences initiales), à développer. Aucun pourcentage global inventé. Les jalons sont des objectifs proposés, pas des résultats acquis.

## 1. Tableau de bord des axes

| Axe historique | Appréciation au 08/12 | Acquis | Lacune principale | Prochain jalon |
|---|---|---|---|---|
| A — Fiabilité | Socle avancé, ouvert | identités, generate, audits PR126–128, 145–156 | imports complexes, walker, identités multi-design, budgets | A1 |
| B — Complétude SV | Socle avancé, ouvert | PR95 consolidé 98/98 ALU et 384/384 cœur ; PR180 | 160/15 résiduels PR156, compositions, X/Z, autres constructions et configurations | B1 |
| C — Connaissances | Socle avancé, ouvert | catalogues typés PR131–132, 154–155, 176–194 | composition, jointures et couverture des familles ; PR245/248/254 candidates | C1 |
| D — Temps/hiérarchie | Avancé localement | PR178–202, pipeline et LSU PR217–244 | 78 obligations DECODE, priorité, intercycle, CDC, retrait | D1 |
| E — CPU | Avancé sur un seul cœur complet | PR65, PR203–244 : 176 cas CPU, oracles ISA bornés | variantes, attribution du retrait, RVFI, erreurs et corpus ISA | E1 |
| F — Confrontation | Socle avancé, ouvert | Z3, Verilator, cocotb, SBY, EQY, preuves et mutants | lien générique statique/dynamique/formel, preuves sur nouvelles architectures | F1 |
| G — Généralisation | Partiel, prioritaire | CV32E40P complet ; CVA6 décodeur/RAS ; IP externes ; PR247/252/253 candidates | CVA6 complet, Ibex, OpenTitan, corpus tenu à l'écart | G1–G5 |
| H — MCP | Opérationnel sur périmètre borné | lecture seule, filtres, pagination, frontières PR129–132, 177–194 | couverture réelle des connaissances, navigation, citations et budgets ; PR245/248/254 candidates | H1 |
| I — Évaluation IA | Pilote uniquement | PR16 mesures de contexte ; PR246/249–251/254 candidates | calibration, corpus indépendant, ablations, évaluation statistique | I1–I2 |
| J — Sécurité | Partiel, à approfondir | laboratoire CSR PR17 et contrats locaux utiles | propriétés de sécurité multi-IP/SoC, GhostGate/HOST | J1 |
| K — Publication | Documentation avancée, publication à préparer | contrats, certificats, audit PR206, transmission | synthèse des preuves, reproduction externe, version expérimentale et articles | K1–K2 |

## 2. Contrats de progrès et de sortie par axe

### A — Fiabilité transversale (P0 historique)
- Reprendre identités de symboles, instances generate/InstanceArray, scopes, includes transitifs, migration, omissions du walker et cohérence AST/index/graphe. Mesurer les omissions et identités ambiguës, distinguer refus attendu et défaut interne.
- A1 : import reproductible de manifestes complexes (filelists imbriquées, packages, defines, includes, paramètres, configurations, chemins) sur CVA6 puis OpenTitan, sans exécuter de commandes arbitraires. PR27-IMPORT-01 et dettes d'identité/capture à réconcilier.
- Sortie du jalon : sources/ordre/configuration/pins exacts, tests positifs et négatifs, oracle indépendant de hiérarchie, différences documentées, refus explicites. Mesurer temps, RSS, tailles et budgets ; PR123-PERF-OBS-01 et PR145-PERF-OBS-01 restent ouverts jusqu'aux mesures pertinentes. Optimiser sur profil mesuré, jamais en supprimant des contrôles.

### B — Complétude sémantique SV (P0 historique)
- [PR145](https://github.com/Antoine310/scientist_parseur/pull/145#issuecomment-7342109625) : 98/98 ALU et 384/384 cœur pour l'inventaire historique PR95, 31 co-admissions avec accord local ; pas une couverture globale. PR146–155 ont caractérisé les 13 omissions et rapproché les cinq cibles dans leurs contrats exacts ; ne pas effacer les dettes générales de capture.
- [PR180](https://github.com/Antoine310/scientist_parseur/pull/180#issuecomment-7478945713) : population PR156, 2434/2594 cœur, 118/133 ALU, 160/15 résidus. Événements de refus 927/13, non additifs aux sites. Inventaires de tops différents non additionnables.
- B1 : recalculer la partition exacte sur référence gelée, inventorier les résidus, distinguer omissions, hors domaine, refus, candidats et qualifications, prioriser les familles réellement bloquantes dans CVA6/Ibex. Maintenir l'objectif de caractérisation complète du périmètre convenu ; ne pas réduire le dénominateur pour atteindre 100 %.
- Étendre compositions, casts, signe/largeur, sélecteurs dynamiques, fonctions/arguments, boucles, tableaux/agrégats/structs/unions, casez/casex/inside, initialisations, X/Z et ordonnancement selon les dettes. Fixtures combinatoires déterministes et oracles indépendants ; simulation à quatre états lorsque requise. Pas de généralisation automatique des modèles binaires.
- Sortie : inventaires réconciliés par identité stable, admissions et refus justifiés, tests de régression et nouveaux corpus ; toute limitation maintenue au backlog. Ne pas promouvoir automatiquement dans le graphe.

### C — Base de connaissances versionnée
- C1 : inventaire des producteurs et vues disponibles, schéma commun ou adaptateurs lorsque justifiés, jointures par révision/configuration/instance/occurrence/source exactes. Conserver les rapports natifs et les clés de preuve ; relations de copie, influence candidate, constante locale, garde, priorité, temporalité, observation et preuve doivent rester séparées.
- Distinguer extraction automatique déterministe, preuve générée/vérifiée, observation expérimentale, annotation experte et oracle manuel. Signaler les données non disponibles sans les transformer en zéro. Ne pas présenter les réponses préparées par un expert comme des capacités d'inférence automatique.
- PR245/248/254 proposent des reçus consultables de LSU, minstret/RVFI, RAS, AXI et autres IP ; audit encore à terminer.
- Sortie : matrice producteurs/vues/preuves/refus, vérification hors ligne des citations et tests négatifs sur digest, configuration, identité et pointeur altérés ; exemples de jointures exactes sur deux designs, aucune perte de portée.

### D — Temporalité, writers et hiérarchie
- PR190 : 2415 paires, 38 qualifications locales, 86 exclusions d'élaboration, 78 obligations DECODE ouvertes, 2213 relations syntaxiques non évaluées sémantiquement. PR194 : 42 incompatibilités sous prémisses et 36 témoins modèle, toutes les 78 restent ouvertes. PR202 : preuve locale du registre du contrôleur sous hypothèses reset/horloge dans quatre configurations FPU=0.
- D1 : reprendre ces 78 obligations en distinguant satisfiabilité des gardes, reachability, ordre de writes, priorité effective, D/Q, hold/reset/enable, blocking/NBA et propagation intercycle. Confronter les modèles au RTL et aux traces, sans exiger la résolution artificielle de cas inconnus. Compléter connexions bit à bit, frontières d'événements et CDC selon PR31-EVENT-01, PR52-HIER-01, PR65-PATH-01.
- Sortie : nouveaux reçus attachés aux identités et prémisses, oracles positifs/négatifs, états inconclusifs préservés, aucune latence, causalité, absence de chemin ou sécurité CDC déduite d'une observation partielle. Lier composition temporelle et hiérarchique ; pas de preuve CPU globale par composition non démontrée.

### E — CPU et oracle architectural
- CV32E40P complet épinglé, PR65 puis PR203–244. Certificat PR244 : 176 scénarios, 42 958 lignes CPU, 23 traces ISA distinctes, 136 lignes RVFI (36 inversions de masques), données mémoire/prochain PC/stop à zéro dans le corpus ; écart CI/Cloud 3867 passed/32 skipped vs 3889/10, raison précise non établie.
- E1 : qualifier l'attribution PC/mot et les événements de retrait, distinguer admission ID, compteur minstret, exécution, effets bus/registre, annulation et retrait architectural ; traiter ou borner les divergences RVFI, préserver les données brutes. Vérifier les erreurs mémoire accessibles, CSR, exceptions, IRQ, hazards, branches et stalls selon contrats, sans promettre conformité ISA exhaustive.
- E2 : socle commun transférable sur CVA6 puis Ibex (boot, signatures arithmétiques, branche, load/store, profils de latence, au moins une exception si réalisable) avec oracle ISA indépendant et interfaces adaptées explicitement. Les adaptateurs propres au banc sont autorisés et isolés ; le moteur générique ne doit pas intégrer de cas spéciaux CPU invisibles.
- Sortie : traces et oracle indépendants, effets attendus/interdits, configurations documentées, statuts de chaque champ, écarts non masqués. Visibilité RAM du banc != atomicité système ; diagnostic local != exception accessible ; instruction fetch != retrait.

### F — Confrontation statique / dynamique / formelle
- F1 : établir une chaîne réutilisable de génération ou instanciation de propriétés vérifiant les faits RTLPrep sur le RTL officiel, avec hypothèses, moteur, modèle, trace et verdict identifiés. Conserver Z3, Yosys/SBY, EQY, Verilator, cocotb ; sélectionner le moteur selon la propriété et le domaine binaire/quatre états.
- Propriété prouvée du modèle != propriété prouvée du RTL. PASS/FAIL/UNKNOWN/timeout distincts ; mutants négatifs, covers, non-vacuité et contre-exemples relus. Développer la liaison VCD/FST, signaux/bits, fronts, phases et traces bornées sans extrapoler une corrélation à une causalité. FUT-FORMAL-01 ; FUT-EVIDENCE-BRIDGE-01 reste P3 pour sa généralisation complète, les liens locaux restent axe F.
- Sortie : au moins un contrat transféré à une nouvelle architecture sans duplication sémantique, propriétés attendues et négatives, preuves/observations et leurs limites auditables. Utiliser et améliorer l'audit PR206 sans rendre nécessaire le rejeu intégral des solveurs à chaque audit d'archive.

### G — Généralisation : priorité stratégique de la prochaine campagne
- G0 : CV32E40P référence, tester une autre configuration officielle significative, sans confondre les quatre configurations du contrôleur isolé avec quatre cœurs complets.
- G1 : FUT-CVA6-01, progression sous-hiérarchie puis cœur complet CVA6, configuration officielle reproductible. PR35–48 : décodeur compressé et RAS seulement, pas une validation du cœur complet. Repartir des dépendances réelles, utiliser A1, mesurer élaboration, couverture de capture, identités, refus, erreurs, budgets.
- G2 : benchmark statique et comportemental commun CV32E40P/CVA6. Questions et annotations gelées avant correction ; positives/négatives, hiérarchie, dépendances signal/bit, contrôle, reset, pipeline, mémoire, temporalité et provenance ; oracle indépendant, dénominateurs explicites.
- G3 : Ibex complet proposé comme troisième architecture. Révision et configuration officielles épinglées ; mêmes métriques et tests transférables, banc séparé. PicoRV32 éventuel corpus supplémentaire (Verilog), à arbitrer selon les résultats. Ne pas considérer Ibex déjà validé parce qu'il est intégré à OpenTitan.
- G4 : FUT-OT-01, première IP OpenTitan autonome autorisée et reproductible ; choisir selon dépendances/import et intérêt de sécurité (p.ex. verrouillage, lifecycle, alertes, AES/Key Manager). Puis sous-système interconnecté et étude de faisabilité d'un SoC complet. Le SoC complet est une extension proposée du jalon historique IP autonome, pas un acquis ni un préalable universel. Respecter licences, provenance et configuration.
- G5 : conserver les résultats AXI-Stream, encodeur de priorité, UART des PR247/252/253 ; traiter leurs limites réelles sans multiplier des IP redondantes. Réserver AVANT adaptation un corpus indépendant non utilisé pour régler les règles, les prompts ou les oracles du benchmark final. Séparer corpus développement, calibration, validation et test final ; décodeur CVA6 déjà étudié ne peut être considéré comme entièrement inédit au projet parce qu'absent d'un catalogue.
- Critères de sortie : analyses de plusieurs cœurs complets (objectif proposé CV32E40P, CVA6, Ibex), résultats comparables, limitations mesurées sur corpus indépendants, première IP OpenTitan validée et plan de composition. L'échec d'un import doit produire un diagnostic reproductible et une dette, non un stub présenté comme cœur complet.

### H — MCP et consommation des connaissances
- H1 : inventaire des outils et schémas CLI/API/MCP, parité, provenance vérifiable hors ligne, fraîcheur, refus, pagination et profondeur, budget et temps de requête ; tester vrai protocole stdio. Lecture seule, aucune commande arbitraire, aucun accès hors corpus autorisé. Strict vs exploratoire : pistes non prouvées explicitement distinctes.
- Investigations multi-étapes source -> occurrence -> writer -> garde -> chemin -> preuve ; citations stables malgré chemins et identifiants Slang variables. Tests de citations invalides, preuves absentes, configuration incompatible et pages vides.
- Sortie : tâches d'investigation reproductibles sur au moins deux processeurs et une IP, matrice des connaissances réellement exposées ; FUT-MCP-01, PR15/18 et PR25 à rapprocher. Une vue catalogue manuelle n'est pas équivalente à une nouvelle analyse automatique.

### I — Évaluation scientifique des agents
- I1 pilote maintenant : PR249 Qwen2.5-Coder-0.5B 0/7 dans les trois conditions ; PR250 calibration 3/8, seuil 7/8 ; PR254 deuxième modèle 3/8 rapporté. Conserver tous les résultats négatifs. Mesurer le format, la compréhension élémentaire, le maniement des outils et les erreurs avant d'interpréter le gain. Préfixer seuil et critères, tester modèles capables et divers, ne pas sélectionner uniquement ceux favorables à RTLPrep.
- I2 campagne finale seulement après gel version/contrats, G/H suffisamment validés et protocole indépendant. Évaluer les ablations de la roadmap historique : RTL brut, recherche textuelle, index/AST, flux, faits sémantiques, dynamique/formel, accès MCP. Ajouter condition avec mêmes preuves accessibles en texte sans MCP afin d'isoler contenu vs interface. Distinguer agent statique et agent interactif, information disponible vs raisonnement nouveau. Ne jamais donner au modèle de test son gold par le catalogue ou par les annotations de validation ; stratifier faits accessibles, déduction nouvelle, inconnus.
- Même modèle/version, questions appariées, budgets documentés (tokens, outils, temps), règles d'arrêt, seeds/répétitions, notation en aveugle, oracles indépendants gelés. Préenregistrer métriques : exactitude, citations vérifiables, abstention calibrée, erreurs causales, hallucinations, coût/latence/tokens, appels d'outils ; résultats par architecture et type de question, incertitude sur écarts appariés (méthode adaptée, pas de pseudo-réplication).
- Sortie : protocole et résultats reproductibles avec un ou plusieurs modèles calibrés selon règle fixée, corpus indépendant, résultats négatifs inclus. Aucune promesse de gain, aucune conclusion générale sur MCP à partir de 0/7, pas de faux benchmark final. FUT-AGENT-01 / PR16-BENCH-01.

#### I1 et I2 — populations et comparaisons (révision du 12 décembre)

Le pilote Qwen2.5-Coder-3B de #279 reste une référence I1 de calibration, avec ses échecs. Aucune extrapolation à une autre configuration. Geler les critères d'éligibilité avant mesure du gain, conserver les gains nuls ou négatifs.

En I2, stratifier par capacité mesurée indépendamment, contexte, ressources, coût et outils. Le nombre de paramètres seul est insuffisant, notamment pour les MoE. Commencer si nécessaire avec un modèle de pointe et un intermédiaire, étendre aux compacts selon faisabilité. GPT, Claude, Gemini, Qwen et le modèle de développement si identifiable sont des candidats. Vérifier versions et disponibilité à la date des essais, accès, budget et confidentialité. Privilégier API officielles ou exécution locale reproductible. Distinguer modèle, interface, agent et configuration de raisonnement.

Mesurer d'abord les effets appariés par modèle, puis l'interaction représentation × capacité. Tester si un intermédiaire ou compact équipé rejoint un modèle de pointe sur RTL brut à ressources documentées. Isoler contenu, format compact et interface directe/MCP. Réserver de nouvelles tâches et architectures à l'écart de l'adaptation, déclarer les expositions du modèle de développement. Mesurer l'acquisition du contexte et amortir préparation et maintenance. Les modifications RTL exigent des oracles indépendants et des contrôles de non-régression.

### J — Applications de sécurité matérielle
- J1 : propriétés défensives sur RTL autorisé : isolation et non-interférence, privilèges, verrouillages, transitions interdites, reset et alertes ; distinguer dépendance syntaxique, influence faisable, politique de sécurité et vulnérabilité démontrée. Cas positifs, négatifs, mutants/contre-exemples et oracles indépendants.
- Préparer démonstration GhostGate/HOST sur périmètre autorisé, selon exigences officielles vérifiées ; aucun résultat de concours supposé. OpenTitan est un pont naturel entre G et J. MJOLNIR reste P3 différé, audit technique/juridique préalable.
- Sortie : au moins un cas de sécurité reproductible sur architecture/IP réelle, contrat et preuve explicites, diagnostic agent comparé aux références, limites et faux positifs conservés. Ne pas attendre la fin de tout G pour commencer un pilote défensif.

### K — Documentation, publication, reproductibilité
- K1 dès maintenant : tableau de pilotage, backlog avec IDs permanents, contrats, versions, archives, guides et schémas ; commandes locales copiables, audit distant par assistant quand faisable. Mesurer coût de reproduction, préserver erreurs historiques et résultats négatifs.
- K2 : version expérimentale gelée, protocole, jeux de référence autorisés, reçus, guide reproductible par un tiers, article/thèse : hypothèses H1 fiabilité, H2 transférabilité, H3 utilité agent, J applications. Références HDLxGraph/RepoGraph/CodexGraph comme motivations à vérifier, pas preuve de gain. Documenter menaces à la validité, échecs et limites.
- Sortie : reproduction indépendante des résultats centraux, version citée, comparaison justifiée, séparation preuves locales/conclusions générales. Pas de pourcentage de thèse déduit du nombre de PR.

## 3. Séquence proposée — jalons obligatoires, PR indicatives

Ne pas réserver de numéros GitHub. Les numéros 255+ dépendent du mainteneur et des PR existantes. Les lots sont scientifiques, pas des quotas de fonctionnalités. Ne planifier en détail que les 3–5 prochaines PR, réviser après chaque lot avec justification. Une PR peut se scinder si un problème réel est découvert. Un échec documenté peut justifier une PR de correction dans le même lot.

| Ordre | Lot / PR indicatives (titres de travail, non réservés) | Livrable et porte de sortie |
|---|---|---|
| 0 | Certification des PR245–254 ; inventaire des dettes A–K et exposition réelle | Audit des nouveaux oracles/citations/traces ; aucun gain LLM revendiqué ; lots cohérents proposés, accord de fusion obligatoire |
| 1 | A1/G1 : manifestes CVA6 ; sous-hiérarchie ; première élaboration cœur ; inventaire commun ; correction générique d'un blocage mesuré | Configuration épinglée, manifeste et AST/index/graphe réels, omissions/refus mesurés. Si échec, diagnostic exact et plan ; pas de stub |
| 2 | G2/B1/C1 : corpus d'annotations commun ; audit des résidus CV32E40P et CVA6 ; correctifs génériques par famille ; consultation des nouveaux faits | Mesures comparables avant/après, aucune régression, liste des dettes mise à jour |
| 3 | E1/E2/D1 : oracle CPU partagé, boot CVA6 puis mémoire/branche, attribution et temporalité ; reprendre RVFI/DECODE | Banc et oracle isolés ; échecs et hypothèses conservés ; transfert démontré sur périmètre borné |
| 4 | G3/A1 : Ibex manifeste et cœur complet ; benchmark commun et correctifs ; socle CPU | Même métriques et protocole, nouvelle architecture sans règles cachées |
| 5 | G4/J1/F1 : sélection IP OpenTitan, import et élaboration ; contrat de sécurité ; preuve et mutant ; liaison intermodules | Première IP réellement analysée ; plan documenté sous-système/SoC |
| 6 | G5/H1 : variantes CV32E40P, IP complémentaires pertinentes, provenance et navigation multi-design ; contrôle du corpus réservé | Matrice exposition/limites, corpus final non contaminé |
| 7 | I2/K2/J1 : gel version et protocole ; évaluation appariée ; étude sécurité ; reproduction et rédaction | Résultats et incertitude, aucun gain préjugé, documentation et limites |

En parallèle : A/B/C/D/F/H/K doivent progresser selon les blocages mesurés et les dettes P0 existantes ; I1 peut continuer en pilote borné ; J1 peut commencer sur des IP simples. Ne pas laisser un axe prioritaire sans état ni justification pendant deux revues de lot. Les ordres 1–7 sont des recommandations, pas une obligation d'attendre tous les jalons précédents pour traiter une dette. Toute modification substantielle de l'objectif, du corpus final ou des critères de sortie requiert validation du mainteneur.

## 4. Pilotage anti-dérive

Avant chaque PR : annoncer axe(s), jalon, IDs de dette, hypothèse, périmètre exact, état de référence, oracle indépendant, critères de réussite/refus, non-régression, coût et livrable. Expliquer pourquoi la PR est la meilleure prochaine étape ; si elle n'a pas de lien avec A–K, ne pas la lancer sans accord. Ne pas choisir une PR pour le seul nombre de tests, de lignes ou de résultats faciles.

Après chaque PR : ajouter une fiche dans le backlog/transmission ou un journal de pilotage, avec head/base/arbre, CI, archives, faits nouveaux, dénominateurs, limites restantes, dettes créées/partiellement résolues/closes (preuves), statut, prochaine étape. Ne pas réécrire les anciennes preuves. Lors de chaque revue de lot : tableau A–K actualisé, écarts au plan, blocages, trois à cinq PR suivantes et critères de sortie, décision de poursuite. Ne pas affirmer qu'un axe est terminé sans preuves de sortie.

Processus Git : PR brouillons empilés sur branches distinctes si autorisés, heads et bases exacts ; éviter l'accumulation illimitée. Proposition de lot courant 3–8 PR cohérentes, à ajuster selon difficulté ; faire un point avant d'engager le lot suivant. Pas de modification directe de main, de fusion automatique, de squash/rebase/force push ou de désactivation des checks. Réutiliser validations précédentes quand les entrées sont identiques, campagnes CI complètes conservées, contre-audit indépendant et un rejeu local ciblé par lot. Vérifier arbres et parents avant/après, attendre accord explicite de fusion, puis clôture sur CI push et archives. Distinguer incident infrastructure d'échec scientifique et documenter toute exception. Ne pas annoncer d'audit complet si seuls des résumés ont été vérifiés.

## 5. Fiche type de PR / revue

- Axe(s) / jalon / dettes historiques :
- Hypothèse et justification du choix :
- Corpus, révision, configuration, périmètre, exclusions :
- État avant (dénominateur et références) :
- Oracle indépendant et contrôle négatif :
- Critères de sortie fixés avant exécution :
- Résultats réels, refus, inconnus, contre-exemples :
- Preuves, SHA, CI, archives et état de certification :
- Dettes ouvertes/partielles/closes (raison et preuve) :
- Prochaine action, dépendances et éventuel écart à la feuille de route :

## 6. Références prioritaires

[PR145](https://github.com/Antoine310/scientist_parseur/pull/145#issuecomment-7342109625), [PR180](https://github.com/Antoine310/scientist_parseur/pull/180#issuecomment-7478945713), [PR190](writer-pair-refresh-pr190.md), [PR194](writer-guard-catalog-pr194.md), [PR202](controller-symbolic-formal-pr202.md), [PR65](cv32e40p-core-pr65.md), [CVA6 décodeur](cva6-first-compressed-decoder.md), [CVA6 RAS](cva6-ras-pr46.md), [PR244](official-rvfi-observations-pr244.md), [clôture PR244](https://github.com/Antoine310/scientist_parseur/pull/244#issuecomment-7515792085), [PR245](https://github.com/Antoine310/scientist_parseur/pull/245), [PR246](https://github.com/Antoine310/scientist_parseur/pull/246), [PR249](https://github.com/Antoine310/scientist_parseur/pull/249), [PR250](https://github.com/Antoine310/scientist_parseur/pull/250), [PR254](https://github.com/Antoine310/scientist_parseur/pull/254). Le backlog permanent et les certificats des PR font foi pour tous les périmètres non détaillés ici.
