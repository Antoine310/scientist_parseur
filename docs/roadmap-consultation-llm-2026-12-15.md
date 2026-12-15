# RTLPrep — Consultation unifiée des connaissances pour les LLM

15 décembre 2026 — orientation proposée par le mainteneur après la campagne 305–417. Complément de la [roadmap A–K](roadmap-pilotage-2026-12-08.md) et de l'[état de l'art](etat-art-2026-12-15.md). Référence intégrée : 46caa134e00ea9f50bb59f0e41407214f4a7de7f, arbre 0fc3f40364e5b4baaf5f9a78e81fd328388b547f. Les jalons ci-dessous sont à réaliser, non acquis. Ne pas réserver de numéros de PR ; découper par contrats et annoncer les lots avant développement. Les dettes historiques, priorités P0/P1/P2/P3, complétude élaborée, RQ1–RQ3 et exigences d'audit restent valides.

## 1. Direction

Reprendre le principe de facilité d'accès de hdl-kgraph (requêtes orientées questions, sélection indexée, synthèses et navigation), l'enrichir de toutes les connaissances que RTLPrep sait produire, et continuer à accroître leur fidélité. Ne pas simplifier la sémantique interne au seul motif de réduire les tokens. Ne pas imposer SQLite, une nouvelle IR, un graphe unique ou une refonte avant une mesure comparative. Le RTL reste la référence ; MCP n'est qu'un transport. Aucune affirmation de supériorité avant benchmark commun.

Architecture logique cible (non implémentée) :

    RTL + configuration + outils EDA
        -> analyses et contrats existants
        -> catalogue de faits qualifiés, provenance, lacunes
        -> index et jointures déterministes
        -> services de consultation par intention et budget
        -> vues résumé / contexte / détail / preuve
        -> CLI, API Python, MCP (même réponse logique)
        -> LLM, avec possibilité de relire le RTL

Le moteur effectue la résolution, les jointures et les parcours déterministes ; le LLM interprète les connaissances, formule ses hypothèses et raisonne. Pas de LLM caché chargé de produire les faits. Préserver les interfaces historiques et les oracles. Une vue ne peut pas promouvoir un résultat lexical en preuve, un chemin structurel en chemin réalisable, ni une observation en vérité universelle.

## 2. Familles à rendre accessibles

| Famille | Consultation visée | Contrat et limites à conserver |
| --- | --- | --- |
| Configuration, fichiers, includes, macros, types, packages, paramètres | identifier, déclarations, provenance | identité exacte, profil, empreinte, refus et dépendances transversales |
| Hiérarchie, generate, instances, ports, connexions | naviguer, parents/enfants, impact structurel | distinction définition/instance, branches actives, ports ouverts/constantes et sélections |
| Signaux, expressions, affectations, conversions | origine et usages, opérandes, types et largeurs | identité symbolique et coordonnées, macro vs physique, signé/non signé, positions de bits |
| Lectures, écritures, transferts et chaînes | producteurs/consommateurs, fan-in/out, chemin local/intermodule | alternatives, limites de profondeur, cycles, liaisons partielles et refus |
| Gardes, branches, priorités et processus | contexte de contrôle, conditions d'écriture | conjonction locale vs faisabilité, priorité établie vs ordre inconnu |
| Événements, reset, maintien, NBA, transitions | comportement temporel et causal | phase, domaine, latence, hypothèses ; X/Z et intercycle non qualifiés restent explicites |
| Simulations, traces, preuves, contre-exemples, tests CPU | évidence, hypothèses, vérification ciblée | propriété/configuration/domaine/méthode/verdict ; ne pas inférer de garantie globale |
| Inventaires, omissions, résidus, divergences, budgets | état de connaissance et abstention | dénominateurs par famille ; distinction non recensé/non représenté/non qualifié/non livré |

Inventorier aussi les vues historiques et leur niveau d'exposition actuel (notamment native_delivery, native_chains, native_compact, mcp_server et catalogues d'évidence). Ne pas prétendre qu'elles partagent déjà toutes les mêmes identifiants. Préserver la correction RQ1-LOC-01 (#335–336) : ne pas joindre par un ordinal historique non vérifié ou une ligne seule. Recenser ce qui n'est pas accessible ; chaque nouvelle famille de connaissance doit disposer d'un chemin de consultation ou d'une dette explicite.

## 3. Contrat de consultation

Noms ci-dessous indicatifs, à confronter à l'API existante plutôt que multiplier les outils. Une requête peut partir d'un nom, d'une instance/configuration, d'une coordonnée fichier/ligne/colonne ou d'un identifiant stable. Le LLM ne doit pas connaître a priori un ordinal interne. Ambiguïté : fournir candidats typés, ancrés, et moyen de désambiguïser ; jamais sélectionner arbitrairement un homonyme.

| Intention | Exemple de service | Résultat minimum |
| --- | --- | --- |
| Orientation | design_overview, search | tops, profils, familles disponibles, identités et candidats |
| Navigation structurelle | hierarchy, port_map, who_instantiates | instances, paramètres, ports et liaisons qualifiées |
| Contexte d'un signal | signal_context | déclaration, type, bits, écritures, lectures, gardes, événements et liens utiles disponibles |
| Origine/conséquences | trace, impact | chemins, alternatives, frontières, relations typées ; impact potentiel, non garantie de correction |
| Comportement | transition_context | événements, gardes, reset, maintien, priorités qualifiées, inconnues |
| Justification | evidence, source | identifiant de fait, coordonnées, preuve/observation, hypothèses, verdict, référence RTL |
| État de la connaissance | coverage, explain_refusal | famille, périmètre, lacunes, statut, moyen de poursuivre |

Réponse logique minimale : version du schéma, empreinte du profil/instantané, requête normalisée, résultats, références stables, niveau de qualification, limites pertinentes, compte connu/retourné, état de complétude de la consultation (pas du matériel), continuation et coût estimé si disponible. Si le dénominateur est inconnu, le dire. Une réponse vide n'est pas une preuve d'absence. Distinguer recherche incomplète, budget atteint, données absentes, ambiguïté, erreur et refus scientifique.

### Divulgation progressive et budget

| Vue | Usage | Garantie |
| --- | --- | --- |
| Résumé | S'orienter | faits essentiels avec qualification et lacunes pertinentes, références ouvrables |
| Contexte | Répondre à une question | sélection de relations, expressions, gardes et événements nécessaires, alternatives et frontières |
| Détail | Approfondir | faits exacts, coordonnées, RTL ciblé et identités |
| Preuve | Vérifier une affirmation | hypothèses, méthode, domaine, verdict et références aux artefacts |

Tester JSON compact, tables à dictionnaire, texte structuré, extraits RTL ciblés et hybride, à contenu équivalent. Réutiliser les identités et dictionnaires par profil/session sans rendre une réponse incompréhensible seule ; prévoir résolution des références et invalidation. Ne jamais cacher une alternative pertinente pour satisfaire un budget. Budget en tokens estimés avec tokenizer/version déclarés, limite d'octets, profondeur, nœuds, lignes, durée ; continuation stable, pagination et ordre déterministe. Une limite atteinte ne doit pas devenir un résultat négatif. Préférer RTL direct si une lecture locale suffit. Mesurer l'utilité des résumés, le coût des descriptions d'outils et les répétitions d'empreintes.

### Indexation et actualisation

Évaluer d'abord les index existants et les coûts de chargement, puis un prototype SQLite ou index équivalent (clés composées profil/instance/symbole/site, index inverse des relations, ancrage source). Les tables dérivées sont reconstruisibles ; conserver les faits de référence et leurs niveaux. Résumés précalculés seulement si valides pour la configuration. Aucune fusion automatique de deux instances homonymes. Lecture seule, aucune voie arbitraire vers des fichiers ou outils EDA depuis une requête. Si index périmé, refus explicite.

Pour les modifications : identité de profil incluant sources, includes transitifs, macros, paramètres, versions et dépendances ; invalidation conservative, reconstruction complète de secours. Une modification de package ou d'include peut affecter de nombreuses instances. Tester équivalence mise à jour/rebuild, suppression, renommage, modification de configuration, changement macro/type, interruption, cache périmé. Ne jamais réutiliser une preuve d'un autre profil. Mesurer à froid/chaud et coût amorti sur plusieurs questions et révisions.

## 4. Séquence proposée, par contrats (axes A–K conservés)

| Jalon | Livrable | Contrôle d'acceptation |
| --- | --- | --- |
| Q0 — État de l'art + inventaire | fiches épinglées, matrice par propriété, correspondance outils/vues/familles RTLPrep, dettes d'accès | toutes les familles existantes recensées avec identité et limites ; pas de fonctionnalité concurrente supposée absente |
| Q1 — Contrat de jointure et découverte | catalogue de capacités, identités stables et adaptateurs vers vues existantes ; recherche par nom/source/instance | homonymes, instances répétées, changements de profil, ancienne erreur RQ1-LOC-01, refus et champs manquants ; cardinalités/ensembles préservés |
| Q2 — Requêtes de haut niveau | orientation, hiérarchie, ports, producteurs/lecteurs, contexte de signal ; CLI/Python/MCP | oracles indépendants sur microcases et mêmes configurations CPU ; parité exacte, pagination, ambiguïtés et budget ; pas de perte de faits qualifiés |
| Q3 — Relations comportementales | parcours intermodule, bits, gardes et événements, transitions locales, accès aux preuves | alternatives et frontières, différence structure/faisabilité, priorité inconnue, reset et NBA, cas négatifs ; conserver les résidus 78 DECODE / 36 RVFI et autres dettes |
| Q4 — Sélection et formats | résumés progressifs, contexte hybride, identifiants courts et budget explicite | comparer formats à contenu égal puis sélection à budget égal ; mesurer omission d'éléments indispensables, refus, exactitude et coût ; ne pas optimiser sur corpus réservé |
| Q5 — Index et actualisation | prototype indexé puis incrémental si bénéfice | équivalence avec références et rebuild, invalidation complète, coût de construction/stockage/latence, contrôle mémoire et temps |
| Q6 — Benchmark concurrent | hdl-kgraph puis HDLxGraph, témoin lexical fort et RTLPrep | révision, corpus et question identiques, oracle indépendant, rapport offline et agent séparés, résultats négatifs et refus |
| Q7 — Évaluation LLM | pilote, puis corpus indépendant gelé et campagne RQ3 | protocole pré-enregistré, modèles de plusieurs capacités, mesure de réussite/coût/abstention, absence de fuite et rapport des échecs |

Ordre adaptable selon dépendances : établir Q0–Q2, commencer un pilote RQ2 hors ligne sans attendre Q5 ; Q3 et complétude peuvent avancer sur des composants distincts ; Q4/Q5 justifiés par profils mesurés. Prioriser un petit nombre de PR autonomes et éviter une nouvelle pile de 100 PR. Chaque lot précise axe, dette, référence, oracle, acceptation, refus, non-régression, coût et livrable. Respecter les autorisations de fusion et la CI en vigueur ; la mutualisation 305–417 était une autorisation spécifique, pas une permission générale de modifier les règles. Aucun changement de workflow pour accélérer une expérience.

## 5. Protocole commun proposé RQ1/RQ2/RQ3

### A. Reproduction et benchmark hors ligne (sans inférence)

Reproduire d'abord les quatre questions hdl-kgraph sur son corpus épinglé, puis des questions analogues sur CV32E40P, CVA6 RV64 et corpus indépendants compatibles. Si un outil ne peut pas élaborer le profil, enregistrer l'échec ; ne pas changer les entrées pour avantager un bras. Ajouter des tâches de type, largeur, déclaration inter-fichiers, connexions, gardes, bits, temporalité, impact et sources, y compris questions impossibles ou ambiguës. Figer les cibles et réponses indépendamment des moteurs. Les tâches publiques de développement et les quatre variantes #415 sont exclues de l'évaluation finale.

Comparer au minimum RTL brut + outils communs, recherche lexicale forte avec fenêtres et index, hdl-kgraph, HDLxGraph lorsque compatible, RTLPrep historique et RTLPrep consultation unifiée. Contrôler variantes même contenu/différents formats, même format/différents faits, sélection, MCP vs accès direct. Mesurer couverture, exactitude, provenance et statut de preuve en plus des tokens. Ne pas compter une réponse vide comme économie. Conserver tous les dénominateurs et refus ; résultats appariés et populations incompatibles séparées.

### B. Évaluation de véritables agents (sur autorisation distincte)

Même modèle exact, configuration, effort, outils communs, questions, budgets, accès RTL et ressources. Modèles frontier, intermédiaires et compacts ; Codex actuel candidat si version identifiable, Qwen et autres familles à vérifier ; pas de priorité de fournisseur ni présomption de gain. Conserver les échecs Qwen historiques. Répartir l'ordre des conditions, répéter, isoler sessions et caches, mesurer cache froid/chaud séparément ; aucune solution ni oracle accessible, empêcher contamination et accès aux autres bras. Geler corpus/questions/oracles en dehors du dépôt de développement. Noter à l'aveugle si possible, unité statistique par famille indépendante, analyses appariées, dispersion et incertitude ; éviter de compter des instances répétées comme indépendantes. Estimer taille d'échantillon et critères primaires avant campagne finale.

Métriques :
- qualité : réponse exacte, citations vérifiables, identification, causalité justifiée, temporalité, abstention, hallucinations, omissions nécessaires ; pour modification autorisée, validité syntaxique, fonctionnelle et propriétés de sécurité, non-régression ;
- ressources : tokens entrées/sorties et raisonnement si observable, cache création/lecture, description outils, appels et tours, durée, latence, coût effectif ;
- infrastructure : préparation à froid, mises à jour, mémoire, stockage, chargement, requêtes ; amortissement sur N questions et changements ;
- robustesse : erreurs MCP, timeout, non-réponse, budget dépassé ; analyses intention de traiter et conditionnelles distinctes, pas d'exclusion silencieuse.

Hypothèses réfutables : Q2/Q4 réduisent les étapes de recherche sans dégrader l'exactitude ; Q3 apporte un gain supplémentaire sur les questions comportementales vs structure seule ; l'avantage dépend de la dispersion, de la taille et de la capacité du modèle ; un modèle intermédiaire enrichi peut éventuellement égaler un modèle frontier brut, mais l'absence de gain est un résultat. Le coût de construction peut annuler le gain pour un faible nombre de questions. Définir critères et marges avant observation, publier résultats nuls et négatifs.

## 6. Reprise opérationnelle

Les prochains contrats doivent relier explicitement complétude (A–D/G), preuves (E/F), consultation (C/H), coûts et agents (I), sécurité autorisée (J) et reproductibilité (K). Commencer par Q0/Q1 avec les documents existants, sans effacer leur historique ni rejouer sans justification les validations acquises. Vérifier les archives 412–417 et limites du contre-audit ; la disponibilité native Cloud manquait pendant leur développement. Une CI verte ne constitue pas un nouveau contre-audit scientifique. Toute intégration de code externe doit être justifiée, attribuée et conforme à sa licence ; reprendre des principes n'exige pas de copier du code.

Ce document autorise la préparation des prochains contrats, pas une campagne d'inférence payante, une fusion hors autorisation, ni un changement de workflow. La priorité scientifique est une connaissance complète et fidèle sur son périmètre, rendue facilement consultable, puis une évaluation indépendante de son utilité.
