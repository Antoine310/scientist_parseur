# Pilotage du lot CVA6

## État contradictoire du 8 décembre 2026

Le point intégré est `main` à `9a67b7fb15938e166bfd4dec3f7850fe34236bf7`.
Le lot de départ est la tête candidate `ef50145369b0562ecf83a35cfd3991be10ced9df`
de #254. Les dix PR #245–254 sont ouvertes en brouillon. Une nouvelle
lecture des métadonnées Actions et des commentaires associe 50 jobs
réussis et distincts à chaque head et retrouve les dix certifications
pré-fusion. Cela actualise le statut de la pile du
[document de pilotage](roadmap-pilotage-2026-12-08.md), conservé à
l'identique. La vérification réutilise les audits archivés et ne les
rejoue pas. Résultats intégrés et candidats restent séparés.

| Axe | État vérifié et limite structurante | Statut du prochain jalon |
| --- | --- | --- |
| A | Import générique actuel pour listes littérales. Variables CVA6, dépendances gitlink et configuration bloquent la reproduction du cœur. | A1 ouvert, prioritaire |
| B | Contrats historiques ALU et cœur CV32E40P, dont 160/15 résidus dans l'inventaire PR156 à la référence #180. Aucun dénominateur CVA6 comparable. | B1 ouvert |
| C | Catalogues natifs et reçus typés. Les reçus supplémentaires #245/248/254 sont candidats. Jointure exacte configuration/instance à établir. | C1 ouvert |
| D | Contrats locaux de writers, pipeline et LSU. Les 78 obligations DECODE et la composition des frontières d'événements restent ouvertes. | D1 ouvert |
| E | Cœur CV32E40P et 176 scénarios à la référence #244. Le retrait et les limites RVFI restent ouverts. Le banc CVA6 complet manque. | E1 et E2 ouverts |
| F | Chaîne d'oracles et preuves sur périmètres bornés. Liens automatiques entre analyse, simulation et preuve encore partiels. | F1 ouvert |
| G | CVA6 étudié sur décodeur/RAS. AXI-Stream, encodeur et UART restent des études d'IP. CVA6 complet, Ibex et OpenTitan ouverts. | G1 prioritaire, G2–G5 ouverts |
| H | MCP en lecture seule et preuves sourcées candidates. Navigation multi-design et preuve de fraîcheur par configuration restent à étendre. | H1 ouvert |
| I | Deux calibrations candidates à 3/8 et pilote candidat à 0/7. Ablations de contenu et d'interface et corpus final indépendant restent ouverts. | I1 pilote, I2 ouvert |
| J | Laboratoire CSR et contrats locaux. Isolation, alertes et intégration défensive multi-IP restent au programme. | J1 ouvert |
| K | Documentation et certificats reproductibles par contrat. Reproduction externe et version expérimentale gelée restent à établir. | K1 en cours, K2 ouvert |

Les objectifs à maintenir explicitement sont la configuration officielle
alternative de CV32E40P, le corpus final gardé hors réglage, les essais
quatre états prévus pour les contrats qui en dépendent, les frontières
reset/clock gating/CDC, les liaisons statique–trace–preuve, l'ablation avec
les mêmes preuves sous forme de texte, et le pilote défensif OpenTitan.
Les études AXI-Stream, encodeur et UART contribuent à G5. Elles ne
satisfont pas les critères multi-CPU de G1–G3. Les recherches
`FUT-OT-01`, `FUT-DEMO-01`, `FUT-MJOLNIR-STUDY-01` et
`FUT-EVIDENCE-BRIDGE-01` gardent leur portée et leurs priorités.

## Contrats proposés avant développement

### Importer la filelist du cœur CVA6

- **Axes et dettes** A1/G1/K1, `PR27-IMPORT-01`, `PR50-PIN-01`,
  `PR35-CVA6-01`, `FUT-CVA6-01`.
- **Pourquoi** Le premier refus se situe avant slang, à la première
  référence à une variable de chemin. Le résoudre séparément permet
  d'attribuer les futurs refus à la configuration ou à l'élaboration.
- **Hypothèse** Des liaisons de chemin explicites, bornées à la racine
  autorisée, suffisent à reproduire l'ordre de la liste de compilation
  officielle et de sa liste HPDcache imbriquée.
- **Périmètre** `core/Flist.cva6`, commit
  `742dc82a0c706e0a3bfb98b709fd3ee06d50d12a`, cible
  `cv32a6_imac_sv32` et gitlinks utilisés par ces listes. Import et
  provenance des entrées explicites, sans conclure à l'élaboration du
  cœur ou à la fermeture des includes transversaux.
- **Oracle et critères** Inventaire ligne par ligne indépendant des deux
  listes contre les blobs Git des checkouts épinglés. Comparer ordre,
  includes, empreintes et configuration. Refuser liaison absente,
  mauvaise révision, source manquante, expansion shell et chemin hors
  racine. Aucune sortie partielle n'est admissible.
- **Non-régression et coût** CLI et format existants sans liaisons,
  tests positifs et négatifs ciblés, rejeu CVA6 et CI 50 jobs. Temps et
  RSS portent sur l'import seul. `PR123-PERF-OBS-01` et
  `PR145-PERF-OBS-01` restent ouvertes.

### Élaborer le vrai cœur CVA6 épinglé

- **Axes et dettes** A1/G1, `PR35-CVA6-01`, `FUT-CVA6-01`,
  `PR27-IMPORT-01`, `PR50-PIN-01`.
- **Pourquoi et hypothèse** Après l'import, appliquer la configuration
  officielle au top `cva6` et identifier les vrais paramètres et types
  d'interface. L'hypothèse est que slang épinglé expose les sous-modules
  du cœur sans boîte noire substituée.
- **Périmètre et oracle** Relever indépendamment dans le RTL officiel les
  points d'ancrage frontend, issue, exécution, LSU, commit et cache.
  Vérifier noms, types et instances réelles après élaboration. Injecter
  une configuration incohérente comme contrôle de refus.
- **Critères et non-régression** Archiver AST et index, versions, RSS et
  diagnostic exact. Tout module manquant, type d'interface incohérent ou
  budget dépassé garde le statut de refus. Geler les entrées et rejouer les
  contrôles historiques CVA6 ciblés et les 50 jobs.

### Établir un inventaire commun CV32E40P et CVA6

- **Axes et dettes** G2/B1/C1, `PR65-PATH-01`, `PR52-HIER-01`,
  `FUT-CVA6-01`, `PR145-PERF-OBS-01`.
- **Pourquoi et hypothèse** Une hiérarchie CVA6 valide permettra de
  mesurer les limites réelles avant de corriger les analyseurs. Une
  projection structurelle commune doit garder des dénominateurs
  indépendants par élaboration.
- **Périmètre et oracle** Sélection gelée de ports, connexions, gardes et
  frontières d'horloge sur les deux cœurs. Annotations sources positives
  et négatives indépendantes du graphe, avec refus et limites comptés.
- **Critères et non-régression** Correspondance par révision, config,
  chemin et source. Refuser identités ambiguës et catégories
  incommensurables. Conserver intégralement les inventaires historiques.
  Mesurer RSS/temps et publier les limites avant tout correctif générique.

### Transférer un premier scénario architectural CPU

- **Axes et dettes** E2/D1/F1, `FUT-CVA6-01`, `PR65-PATH-01`,
  `PR31-EVENT-01`, `FUT-EVIDENCE-BRIDGE-01`.
- **Pourquoi et hypothèse** Sur un cœur élaboré, un programme
  d'amorçage borné avec signature mémoire doit être vérifiable avec un
  oracle ISA indépendant et des adaptateurs de banc séparés par CPU.
- **Périmètre et oracle** Boot, arithmétique et un effet mémoire minimal.
  Comparer la signature et les transactions convenues à l'oracle ISA
  avant de qualifier branche, pièges et attribution du retrait.
  Une signature perturbée doit déclencher le contrôle négatif.
- **Critères et non-régression** Distinguer compilation, exécution,
  signature, événements du bus et retrait. Absence de signature, défaut
  de compilation et timeout restent des verdicts distincts. Rejouer le
  même contrat CV32E40P et conserver les cas RVFI/DECODE existants.

Ce plan indicatif fixe quatre contrats. Son ordre pourra être révisé
après un refus reproductible. Les jalons Ibex et OpenTitan suivent le
socle commun. La calibration LLM est un chantier distinct de G1.

## Résultat du premier jalon

Le [rapport d'import](cva6-core-filelist-import.md) clôt le seul contrat
des entrées explicites pour cette configuration. Le Cloud a vérifié
225 fichiers et 225 occurrences source, sept répertoires include, deux
listes, zéro macro et quatre révisions Git liées. Le contrôle négatif
refuse `TARGET_CFG` absent sans créer de manifeste. Le périmètre A1,
`PR27-IMPORT-01` et `PR50-PIN-01` progresse partiellement. Les includes
transitifs, les types d'interface et l'élaboration restent ouverts pour
G1, `PR35-CVA6-01` et `FUT-CVA6-01`. Aucun axe n'est clôturé.
