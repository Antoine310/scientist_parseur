# RTLPrep — Objectifs 8 et 9

**Prochaine étape · O8-A.** Comparer les fonctions de consultation de RTLPrep,
hdl-kgraph et HDLxGraph sur des questions concrètes. Commencer hors ligne.
L'objectif 9 reste différé. Cette feuille de route ne lance ni inférence ni fusion.

La [finalité doctorale §0.1](roadmap-pilotage-2026-12-08.md) reste le fil conducteur.
Que peut retrouver et déduire un modèle à partir des représentations du RTL,
avec quelle fidélité, à quel coût et dans quels cas le RTL brut suffit-il ?
Le [backlog](rtlprep-backlog.md) conserve les dettes A–K et la
[transmission](rtlprep-transmission.md) consigne les exécutions et leurs limites.

## Réconciliation des plans

Sources conservées séparément dans la [PR #418](https://github.com/Antoine310/scientist_parseur/pull/418),
[plan Q0–Q7](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/roadmap-consultation-llm-2026-12-15.md)
et [état de l'art](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/etat-art-2026-12-15.md).
La correspondance se fait par résultat vérifiable. Les numéros Q ont évolué.

| Plan de la #418 | Travail documenté sur la branche de la #449 | Ce qui reste à établir |
|---|---|---|
| Q0, catalogue et concurrence | État de l'art proposé dans la #418 | O8-A, matrice des capacités, accès et limites vérifiés |
| Q1–Q2, découverte et services | [#439, consultation par nom](objectif-8-consultation.md) | O8-B, orientation, hiérarchie et impact, parité des interfaces |
| Q3, comportement | [Événements](objectif-8-evenements.md), [priorités locales](objectif-8-decisions.md), [chemins](objectif-8-chemins.md), [conditions](objectif-8-conditions.md) | O8-C, composition, bits, cycles et preuves sous hypothèses |
| Q4, sélection et formats | [#444, chemins compacts](objectif-8-compacite.md), [#445, budget](objectif-8-budget.md), [#446, fidélité](objectif-8-fidelite.md) | O8-D/E, sélection progressive, intelligibilité et pertes |
| Q5, index et actualisation | Le Q5 réalisé porte sur les plafonds de consultation | O8-I, mesure et invalidation restent ouvertes |
| Q6, benchmark concurrent | Le Q6 réalisé vérifie les faits nécessaires à 12 questions | O8-F, comparaison externe à reproduire |
| Q7, agents | [7T, pilote CPU](rq3-halt-run.md), [#447, questions publiques](objectif-8-benchmark.md), [#448, front unique](objectif-8-front-unique.md), [#449, contexte partagé](objectif-8-contexte-partage.md) | O8-G/H/J, transfert, réserve indépendante et essais appariés |

**Q9 de la #449 appartient à l'objectif 8.** Il mesure un format fixe.
L'[objectif 9](objectif-9-aiguillage.md) étudiera éventuellement le choix
de la représentation. Son identifiant de recherche est RQ4.

## Objectif 8 — Plan de travail

Les identifiants ci-dessous survivent aux changements de numéro de PR.
L'ordre est indicatif. Une étape peut produire plusieurs PR. Les observations
peuvent justifier de revenir au moteur avant d'optimiser une présentation.

| ID et statut | Travail prévu | Critère de sortie |
|---|---|---|
| O8-A · prochain | Auditer les fonctions disponibles, leur granularité, les versions et les limites des trois outils. | Pour chaque intention, conserver source, commande ou référence, exemple, contre-exemple et statut observé, publié, incompatible ou inconnu. |
| O8-B · partiel | Compléter la recherche par nom, source, profil ou instance, la hiérarchie active, les paramètres, les ports, les producteurs, lecteurs et l'impact potentiel d'une modification. | Vérifier les ensembles attendus, homonymes, instances répétées, tableaux, cycles, chemins alternatifs et refus. Comparer les réponses Python, CLI et MCP. |
| O8-C · partiel | Générer des résumés déterministes lisibles des relations et transitions locales. | Relier chaque fait aux bits, conversions, gardes, ordre des écritures, horloge, reset, phase et limites disponibles. Tester conflits, X/Z et absence d'écriture. Conserver les inconnues. |
| O8-D · partiel | Proposer résumé, contexte, détail RTL puis preuve ou observation à la demande. | Mesurer rappel des faits utiles, étapes, ambiguïtés et omissions par budget. Vérifier une continuation stable, le retour au RTL et une explication des refus. Reprendre le cas V6. |
| O8-E · partiel | Étudier la redondance entre faits de chemins et de sorties de modules, puis les formats texte, tables, JSON et hybrides. | Reconstituer exactement les vues annoncées réversibles avec un lecteur indépendant. Pour toute sélection, publier les pertes de faits et alternatives par rapport à l'oracle. |
| O8-I · ouvert, en parallèle de B–E | Mesurer les index existants et l'intérêt de résumés persistants, d'un index inverse et de mises à jour incrémentales. | Publier temps à froid et à chaud, mémoire, stockage et amortissement. Si le bénéfice justifie un prototype, comparer chaque mise à jour à une reconstruction complète. Sinon consigner le résultat. |
| O8-F · ouvert | Reproduire hors ligne le benchmark hdl-kgraph, puis évaluer HDLxGraph sur les tâches compatibles. | Séparer reproduction des auteurs et comparaison commune. Publier versions, corpus, échecs, dénominateurs et témoins lexicaux. |
| O8-G · ouvert | Transférer les consultations et formats à CV32E40P et CVA6 RV64 en configurations figées. | Comparer avec le RTL et un inventaire indépendant par architecture et famille. Ventiler les erreurs d'identité, de fidélité et de livraison. Préserver une réserve indépendante. |
| O8-H · ouvert | Préenregistrer les questions, oracles, bras, modèles, répétitions, critères et estimation de dépense. | Vérifier l'isolation, le barème et le budget par essai et cumulé, échecs et reprises inclus. Publier un essai à blanc. |
| O8-J · différé | Exécuter les comparaisons LLM après autorisation adaptée au budget et aux modèles. | Publier résultats appariés, cas résolus uniquement avec RTLPrep et cas perdus, incertitude et coûts complets. Décider ensuite du sort de RQ4. |

### Questions de référence pour O8-A et O8-F

Repartir des [quatre tâches agent de hdl-kgraph, révision 7b77bab5](https://github.com/hdl-tools/hdl-kgraph/blob/7b77bab5b546a0a4bd430bbaa17679401a3f4da6/docs/scale/benchmarks.md).
Qui instancie `cdc_2ff_sync` ? Quel est l'impact d'une modification de
`apb4_register_bank` ? Quels sont les domaines d'horloge et leurs traversées ?
Quels sont les ports et paramètres de cette banque ? Vérifier le traitement
des stubs, macros, liens incertains et instances multiples. Distinguer recherche
syntaxique et élaboration. Un croisement repéré ne démontre aucun défaut CDC.

Les auteurs rapportent 46,8 % de réduction médiane des tokens non mis en cache
sur Claude Code (30 essais valides sur 32), avec deux tâches perdantes sur quatre.
Leur médiane de 97,9 % hors ligne concerne un autre protocole de contexte.
Ces chiffres ne fixent aucun seuil de succès pour RTLPrep. Pour
[HDLxGraph](https://arxiv.org/abs/2505.15701), examiner la recherche combinant
AST et flux de données et son adaptation à la tâche. Séparer recherche,
débogage et complétion, documenter la disponibilité du code et des corpus.
Ne jamais présenter une adaptation locale comme une reproduction des auteurs.

### Contrat commun et dettes à garder visibles

- Recenser configuration, sources et includes, macros, packages, types,
  paramètres, hiérarchie, signaux, expressions, processus, transitions,
  inventaires et preuves. Pour chaque famille, indiquer l'accès disponible
  ou une dette. Réutiliser les interfaces existantes quand elles suffisent.
- Joindre les faits par profil, instantané, instance et site contrôlés.
  Préserver RQ1-LOC-01 (#335–336). Une ligne ou un ordinal isolé ne suffit
  pas. Refuser les index périmés. Tester suppression, renommage, modification
  de paramètres, macro, package, include transitif, version et dépendances.
  Prévoir une reconstruction complète de secours et la consultation en lecture seule.
- Rendre version, origine, statut, références ouvrables, limites, compte connu,
  compte livré et suite. Distinguer ambiguïté, absence de données, budget
  atteint, erreur et refus scientifique. Borner tokens, octets, profondeur,
  nœuds, lignes et temps. Ne pas conclure à l'absence sur réponse vide.
- Distinguer information retrouvable dans le RTL, fait représenté, sémantique
  qualifiée et fait livré. Le retour aux sources reste valide quand la
  temporalité ne peut pas être dérivée. Séparer syntaxe, dépendance structurelle,
  influence, faisabilité, exécution, simulation et preuve. Exposer propriété,
  configuration, hypothèses, domaine, verdict et contre-exemples éventuels.
- Garder visibles les 78 obligations DECODE et les 36 divergences historiques
  de masques RVFI du [bilan A–K](roadmap-pilotage-2026-12-08.md), avec leurs
  périmètres d'origine. Vérifier leur état avant toute nouvelle affirmation.
  Conserver oracle ISA, simulation CPU, validation formelle, généralisation
  à d'autres corpus dont OpenTitan, sécurité matérielle et reproductibilité.
