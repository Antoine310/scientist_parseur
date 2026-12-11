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

### Ajustement du contrat d'élaboration

Le premier essai strict RV32 a renvoyé deux erreurs de sélection dans la
MMU et le TLB. La prochaine PR conserve ce refus et ajoute une
comparaison contrôlée avec `cv64a6_imafdc_sv39`, au même commit et avec
les mêmes options de diagnostic. Seul le package de configuration
change dans l'ordre des sources. Le critère de réussite du jalon borné
est une élaboration native strictement réussie et la vérification
d'ancrages sélectionnés. Les erreurs RV32 et tout refus du budget du
moteur restent des résultats distincts. A1/G1, `PR35-CVA6-01`,
`FUT-CVA6-01`, `PR50-PIN-01` et les dettes performance restent suivies.

## Revue du lot import et élaboration native

L'import est vérifié sur deux listes et quatre révisions. Le
[deuxième contrat](cva6-core-native-elaboration.md) livre une élaboration
native stricte RV64, 11 ancrages, le refus RV32 sur deux diagnostics et le
refus d'admission du flux AST à 256 Mio. Aucun index global CVA6 ni
benchmark commun n'est acquis.

| Axe | Après le lot | Jalon suivant |
| --- | --- | --- |
| A | Entrées explicites auditées. Budget mesuré. | A1 partiel, projection bornée et includes transitifs |
| B | Contrats historiques conservés. | B1 ouvert, dénominateurs CVA6 à établir |
| C | Reçus natifs séparés de l'analyse sémantique. | C1 ouvert |
| D | Ancrages du cœur RV64. | D1 ouvert, temporalité et DECODE |
| E | Élaboration RV64 acquise au niveau du compilateur. | E1/E2 ouverts, banc et oracle CPU |
| F | Le statut EDA et le budget sont mesurés séparément. | F1 ouvert |
| G | Premier top CVA6 RV64 complet élaboré par slang. | G1 partiel et G2–G5 ouverts |
| H | Jalons candidats précédents réutilisés. | H1 ouvert, index et navigation |
| I | Calibrations antérieures conservées. | I1 pilote et I2 ouvert |
| J | Objectifs défensifs conservés. | J1 ouvert |
| K | Reproduction locale des deux profils et limites documentées. | K1 en cours et K2 ouvert |

La nouvelle dette `CVA6-CORE-BUDGET-01` impose une étape de projection
générique avant l'inventaire commun. `CVA6-RV32-SLANG-01` maintient le
refus RV32 visible. Aucune dette historique n'est fermée par équivalence
avec le RV64. Les trois prochaines PR indicatives sont la projection
hiérarchique bornée face à l'explosion AST, l'inventaire commun sur les
périmètres effectivement admis, puis le premier scénario architectural
avec oracle indépendant. Pour la projection, comparer la stabilité des
identités au RTL source et à un AST de référence sur petit corpus,
refuser toute identité perdue ou ambiguë et mesurer les budgets sans
changer les plafonds.

## Contrat préalable de projection hiérarchique commune

A1/G1/G2 et `CVA6-CORE-BUDGET-01`, `PR35-CVA6-01`,
`FUT-CVA6-01`, `PR52-HIER-01` et les dettes performance. L'hypothèse
est qu'une lecture directe de la table des symboles élaborés permet
d'inventorier les chemins actifs, leurs parents et leurs ports sans
sérialiser les corps d'instances. Le résultat est une projection
versionnée, avec positions et empreintes des sources explicites.

Le premier oracle est l'index JSON historique et le relevé manuel PR65
pour le CV32E40P complet. Le second contrôle utilise une fixture
avec boucle generate et tableau d'instances dont les chemins sont
définis à la main. Le RV64 est confronté aux ancrages de la #256
dérivés du RTL. Refus si compilation échouée, identité absente ou
ambiguë, limite dépassée ou divergence dans le recouvrement mesuré.
Le contrôle RV32 conserve ses erreurs. Les budgets et comportements
des outils AST, graphe et MCP existants restent applicables à ces outils.
Les comparaisons portent sur la structure déclarée et les interfaces.
Le scénario ISA attend son propre contrat expérimental.

### Résultat de la projection commune

L'[inventaire natif](native-cpu-hierarchy.md) réconcilie 24 instances et
822 déclarations de ports avec PR65 sur CV32E40P. Le RV64 expose 404
instances et 4 121 déclarations de ports sous 1,6 Mo de sortie. Sept
ancrages sources sont rapprochés. Le RV32 reste refusé. G1/G2
progressent sur la hiérarchie active. A1 reste partiel car les
includes transitifs et le pipeline historique sur le graphe CVA6
restent ouverts. `CVA6-CORE-BUDGET-01` est partiellement traitée pour
les identités et interfaces. Les dettes de performance, B1/C1/D1,
le scénario E2 et les autres critères de la revue A–K restent ouverts.

## Contrat préalable du premier scénario E2

E2/D1/F1, `FUT-CVA6-01`, `PR65-PATH-01` et
`FUT-EVIDENCE-BRIDGE-01`. Le premier transfert vise les deux programmes
RV32I de #203, dont les instructions de calcul et store ont les mêmes
effets sur les 32 bits bas dans le domaine testé en RV64. Le benchmark
réutilise l'oracle des octets de signature et sépare l'adaptateur AXI
CVA6 du banc OBI historique. Le dialogue de mémoire est borné et
échantillonné aux ports. La trace d'instructions et les effets vus sur
le bus restent distincts du retrait architectural.

Réussite si le top officiel RV64 produit, après reset, les signatures
distinctes prévues par l'oracle, avec requêtes et réponses AXI
réconciliées. Une attente non résolue, une adresse ou transaction hors
domaine et une signature perturbée doivent rester des refus explicites.
Contrôle au SHA exact, sources épinglées, CI complète et aucune promotion
vers un résultat d'exécution exhaustif. Les deux erreurs RV32 et les
limites AST de la #256 restent suivies.

## Revue du lot hiérarchie active et premiers effets CPU

La [projection commune](native-cpu-hierarchy.md) et les
[signatures communes](cva6-shared-architectural-signature.md) couvrent
deux configurations CPU épinglées. Les comparaisons portent sur des
instances et ports ainsi que deux stores dirigés, avec des oracles
distincts. Les deux contrôles négatifs de signature ont refusé un octet
perturbé dans chaque copie de journal. L'index de signaux et le graphe
complets de CVA6 restent ouverts.

| Axe | État après le lot | Suite |
| --- | --- | --- |
| A | Projection bornée et manifests épinglés pour les essais. | A1 partiel, includes transitifs |
| B | Contrats historiques conservés. | B1 ouvert, familles bloquantes CVA6 |
| C | Nouveaux reçus de hiérarchie et de simulation. | C1 ouvert, jointure exacte des vues |
| D | Chronologie de deux stores observée aux interfaces. | D1 ouvert, priorités et retrait |
| E | Deux signatures communes observées sur deux cœurs. | E2 partiel, latence, loads et branche |
| F | Trace et oracles rapprochés, témoins négatifs. | F1 ouvert, liens aux preuves |
| G | Deux cœurs comparables sur des champs bornés. | G1/G2 partiels, G3–G5 ouverts |
| H | Commande locale de projection. | H1 ouvert, consultation sûre et provenance |
| I | Calibrations antérieures conservées. | I1 pilote, I2 ouvert |
| J | Contrats locaux historiques préservés. | J1 ouvert, IP défensive OpenTitan |
| K | Reproduction documentée sur configurations épinglées. | K1 en cours, K2 ouvert |

Les deux PR du lot traitent une partie de `CVA6-CORE-BUDGET-01` et
de `FUT-CVA6-01`. Aucun axe ni dette transverse n'est clôturé.
Les prochaines PR indicatives sont :

1. **E2/D1** Étendre le dialogue AXI au load et à une attente dirigée.
   Garder le programme et la signature dans le domaine d'un oracle ISA
   commun, réconcilier la totalité des beats et refuser signature ou
   chronologie incohérente. `PR65-PATH-01`, `FUT-CVA6-01`.
2. **B1/G2/C1** Mesurer une famille sémantique commune, sur un corpus
   annoté et gelé avant analyse. Publier refus et dénominateurs par
   configuration, avec identités et provenance croisées.
   `CVA6-CORE-BUDGET-01`, `PR52-HIER-01`.
3. **A1/G3** Importer une configuration officielle d'Ibex avec source
   et version vérifiées, comparaison stricte du top et refus
   documentés. Le même protocole précède OpenTitan.
   `PR27-IMPORT-01`, `PR50-PIN-01`, `FUT-OT-01`.

## Contrats préalables du lot mémoire et provenance

Les brouillons #257 et #258 sont certifiés, avec 50/50 jobs chacun.
`main` est à `9a67b7fb15938e166bfd4dec3f7850fe34236bf7`. Les plafonds,
les contrats et les refus des lots précédents restent servis par la CI.
Ce lot avance les fiches suivantes avant de choisir le suivant.

| Étape | Axe et dette | Hypothèse, oracle et seuil |
| --- | --- | --- |
| Load externe | E2/D1, `PR65-PATH-01`, `FUT-CVA6-01` | L'image de #204 garde ses effets mémoire avec une réponse AXI immédiate ou différée. Oracle ISA #204 et rapprochement exact des beats, adresses, cycles et signatures. Les deux images #203 sont rejouées. |
| Store conditionnel | E2/D1, `FUT-CVA6-01`, `FUT-EVIDENCE-BRIDGE-01` | Un store gardé est visible au port dans la branche exécutée seulement. Les programmes de #227 et l'oracle ISA figent les opérations permises. Toute transaction supplémentaire est un refus. |
| Latence multibeat | E2/F1, `FUT-CVA6-01`, `PR65-PATH-01` | Des pauses inter-beats de fetch peuvent modifier les cycles sans modifier la signature. Vérifier séquence, identifiants, contenu et échéance de chaque beat avec un contrôle négatif temporel. |
| Aliases de provenance structurelle | A1/C1/G2, `PR52-HIER-01`, `CVA6-CORE-BUDGET-01` | Comparer un inventaire de liaisons borné à des annotations officielles gelées des deux cœurs. Garder exclusions et inconnus distincts des liens démontrés. |
| Amorçage Ibex | A1/G3, `PR27-IMPORT-01`, `PR50-PIN-01` | Un manifeste explicite et borné peut matérialiser une variante Ibex. Comparer source, ordre et révision aux manifestes et arbres officiels, avec refus des dépendances non proposées. |

L'ampleur des essais est bornée à une configuration épinglée et des
programmes dirigés. Chaque lot préserve les 50 jobs, contrôle les
SHA exacts et consigne les écarts avant d'engager le suivant.

### Load externe et délai dirigé

La fenêtre mémoire AXI commence à 0, sur 256 octets initialement nuls.
Le banc ne modifie les octets qu'à la collecte de AW et W, d'après le
masque. Un load de quatre octets observe le beat de huit octets de cette
fenêtre. L'oracle reconstruit chacun des octets indépendamment du banc
avec les programmes et l'interpréteur ISA de la #204. Il vérifie aussi
l'association AR/R, l'identifiant de réponse B et le respect des masques.

| Chemin | Délai AR → R | Cycle R | Store final | Cycle B |
| --- | ---: | ---: | ---: | ---: |
| Pris | 1 | 280 | 17 | 297 |
| Pris | 32 | 311 | 17 | 328 |
| Non pris | 1 | 280 | 115 | 293 |
| Non pris | 32 | 311 | 115 | 324 |

Le rejeu Cloud sur Verilator 5.040 a aussi reproduit les deux cas #203.
Les six perturbations de l'octet échantillonné sont refusées. Ces
observations portent sur les interfaces mémoire et les signatures
dirigées. Le retrait, les accès désalignés AXI et la preuve de progression
du pipeline restent ouverts.

### Store conditionnel observé au port AXI

Les quatre cas #227 lisent les octets du SW conditionnel au cycle 269.
Le SW en question est à `0x80000018`. L'interpréteur ISA détermine
indépendamment son exécution attendue. Le banc CVA6 montre un store de
19 à `0x48` après 290 cycles avec la réponse rapide et 321 avec la
réponse différée, uniquement pour le chemin séquentiel. Les quatre
signatures terminales valent 26 à `0x44`. Une copie de la trace avec
un store supplémentaire est refusée. Les traces OBI de la #227 et les
traces AXI donnent les mêmes effets mémoire dans ce périmètre. La
présence des octets dans un beat de fetch laisse l'admission interne et
le retrait ouverts sur CVA6.

### Cadence entre beats de fetch

Les deux images #203 sont rejouées avec zéro ou trois cycles libres
entre deux beats ROM. Le premier beat reste attendu un cycle après AR.
L'oracle vérifie ensuite chaque échéance, adresse, identifiant, contenu
et indication de dernier beat à partir de la requête et de l'image.
Il refuse la même trace si le délai déclaré est changé. Pour les deux
images, la fin de fenêtre passe du cycle 288 au cycle 291. Les écritures
observées et le nombre de beats restent identiques. Les huit cas
mémoire et branche des deux jalons précédents passent avec le banc
modifié et le délai inter-beats par défaut. L'essai porte sur la
cadence de réponse mémoire imposée par le banc. La contre-pression
arbitraire du consommateur et la progression formelle restent ouvertes.

### Liaisons structurales d'entrées scalaires

Seize couples instance-port, huit par cœur, ont été annotés dans les
sources officielles avant extraction. Chaque résultat admis relie une
entrée scalaire directe au symbole scalaire de son instance parente.
Les formes nommées explicites et abrégées sont couvertes. Le reçu
contient le site d'utilisation et la déclaration du symbole résolu.
La vérification indépendante compare les identités et lignes aux
annotations. Le Cloud retrouve 12 liens et quatre refus, dont deux
ports multibits, une sortie et une expression conditionnelle. En
particulier, le `clk` de `cv32e40p_core.if_stage_i` est le signal
`cv32e40p_core.clk`, tandis que `cva6.i_frontend.clk_i` reçoit le
`clk_i` du parent. L'analyse de la génération du signal, des délais
et de la propagation des resets demeure à établir, tout comme
l'ensemble des ports en dehors des 16 couples.

### Premier inventaire Ibex à révision épinglée

Le jalon G3 compare les déclarations CAPI officielles d'Ibex
`ibex_pkg`, `ibex_icache` et `ibex_core` sur
`743aa1ac58a274d569e91814fc1b53e54ff804dd`. Les sources et l'ordre
des dépendances directes sont réconciliés avec les annotations
préenregistrées et les blobs Git. Le Cloud vérifie 24 sources CAPI,
dont huit absentes de l'ancien `rtl/ibex_core.f`. La liste historique
a 17 sources, dont une seule absente de CAPI, le fichier de banque de
registres externe au top `ibex_core`. Le reçu garde les deux listes
entières. Les dépendances des primitives, les includes et la
configuration effective restent à établir par l'élaboration suivante.

### Élaboration native de la configuration Ibex RV32 par défaut

Le manifeste ajoute cinq unités primitives vendored, vérifiées par
blob Git, aux 24 unités Ibex du contrat précédent. Il utilise
`ibex_core` sans surcharge de paramètres ni macro. Deux élaborations
strictes Slang 12.1.0 donnent un reçu identique, 32 instances actives
et 813 ports. L'oracle source rapproche sept ports et trois enfants
directs. Retirer `ibex_pkg.sv` provoque un refus de compilation et
aucune projection. À l'inverse, le retrait exploratoire de
`prim_mubi_pkg.sv` compile encore pour ce profil. Les cinq unités sont
donc des entrées explicites sélectionnées et l'expérience ne démontre
pas que chacune est nécessaire. Le cœur n'inclut pas ici la banque
de registres externe. Les includes transitifs restent ouverts.

### Provenance des includes réellement ouverts

L'expérience A1 utilise les tampons de lecture du préprocesseur de
Slang et distingue ouvertures répétées, sites physiques et fichiers.
Pour chaque ligne, le contre-oracle rapproche le site de la directive
source, le chemin du header, son SHA-256 et les deux blobs Git
épinglés dans le dépôt ou le sous-module propriétaire. Un test sépare
l'include imbriqué de la branche désactivée et refuse un octet de
provenance altéré.

| Profil figé | Ouvertures | Sites distincts | Fichiers |
| --- | ---: | ---: | ---: |
| CV32E40P entier historique | 0 | 0 | 0 |
| CVA6 RV64 | 20 | 20 | 7 |
| Ibex RV32I par défaut | 71 | 26 | 5 |

Le zéro CV32E40P décrit cette exécution de compilation et son
manifeste. Les macros ou variantes non exécutées restent hors
périmètre. L'empreinte historique conserve son contrat sur les sources
déclarées. Le nouveau reçu reste distinct de l'index et du graphe.

## Contrats préalables du lot Ibex dynamique

| Axe et dette | Hypothèse et oracle | Critère de sortie |
| --- | --- | --- |
| E2/G3, `PR65-PATH-01`, `FUT-CVA6-01` | `ibex_core` RV32I et sa banque officielle FF reproduisent les images #203. L'interpréteur ISA est indépendant de la simulation. Les adresses de fetch suivent l'entrée Ibex à `0x80`. | Deux signatures et associations grant/rvalid vérifiées. Perturbation d'un octet d'écriture refusée. |
| E2/D1, `PR65-PATH-01` | Les images #204 conservent leurs effets mémoire sur trois cœurs à deux délais dirigés. La trace d'Ibex sera comparée à l'oracle ISA #204. | Rapprocher tous les loads et stores et refuser un mauvais délai ou contenu. |
| C1/H1, `FUT-EVIDENCE-BRIDGE-01` | Un reçu commun peut exposer les effets réconciliés des trois profils et leurs limites à travers une requête MCP. | Qualifier les types de preuve, la provenance, les refus et les hypothèses, sans dériver le retrait. |

Les essais visent le mode RV32I sans activation CHERIoT ni RVFI.
L'évaluation finale des agents et le corpus réservé restent ouverts.

### Signatures communes sur Ibex

Le banc Verilator relie `ibex_core` à la banque de registres FF
officielle du même commit. Le programme entre à `0x80` sur ce
cœur. Les deux images #203 sont identiques aux images utilisées sur
CV32E40P et CVA6. Les deux exécutions Cloud observent 11 requêtes et
11 réponses d'instruction, puis les valeurs 4 et 5 à `0x40` avec
les quatre octets activés. La réponse data arrive au cycle 10.
Chaque octet terminal perturbé est refusé. Les cycles n'ont de sens
que dans le banc de chaque cœur. L'instrumentation vise les
interfaces et ne qualifie pas le retrait.

### Attente de lecture sur trois cœurs

Les deux images #204 sont rejouées sur Ibex avec une fenêtre de
256 octets initialement nulle. L'écriture par octets précède le load
aligné. Les quatre exécutions donnent les mêmes effets mémoire que
l'interpréteur ISA, CV32E40P et CVA6. La requête de lecture au cycle
9 reçoit `0xfffffff9` au cycle 10 ou 41. Sur Ibex, le dernier
store est acquitté aux cycles 20 et 51 sur la branche prise, 20
et 47 sur la branche non prise. Il écrit respectivement 17 et 115
à `0x44`. Les contrôles négatifs ciblent le contenu du load, son
délai et la signature terminale. Le délai mesure la réponse du banc
dans la configuration dirigée. L'effet sur le retrait reste ouvert.

### Consultation des reçus mémoire multi-cœurs

Le constructeur de catalogue réconcilie dix traces et 30 effets
mémoire à l'oracle ISA #204. Validation Cloud sur archives Actions
pour CV32E40P et CVA6, et sur les journaux bruts du rejeu local
Ibex. La qualification de l'archive GitHub Ibex et de l'ensemble
du catalogue reste à consigner. Le protocole MCP réel a été testé
sur des métadonnées de fixture. La consultation, les refus et les
pointeurs de chaque item sont décrits dans le
[contrat de consultation](shared-cpu-memory-evidence.md).

## Revue après le lot #259–268

| Axe | Avancée du lot et prochain point de contrôle |
| --- | --- |
| A | Includes ouverts et blobs corrélés sur trois profils. La fermeture des variantes reste ouverte. |
| B | Contrats historiques préservés. Sélection d'une famille sémantique commune et de son dénominateur à préparer. |
| C | Liaisons scalaires et effets mémoire avec provenance. Les jointures intercycles restent ouvertes. |
| D | Chronologies de grants et réponses sur des profils dirigés. Writers, CDC et conditions de progression restent au backlog. |
| E | Deux signatures sur trois cœurs et loads comparables. L'oracle de retrait reste à établir. |
| F | Négatifs sur masques, contenu, latence, provenance et dépendances. Les preuves locales historiques gardent leur portée. |
| G | Troisième cœur épinglé, élaboré et simulé en RV32I. Variante alternative CV32E40P, IP OpenTitan et sous-système restent ouverts. |
| H | Reçus d'effets comparés interrogeables en MCP. Les catalogues combinés et l'accès de navigation restent à consolider. |
| I | Corpus de développement à trois cœurs. Mesure appariée et corpus réservé restent à préparer. |
| J | Contrats historiques préservés. Première IP OpenTitan à sélectionner sous un objectif défensif. |
| K | Reproduction locale et 50 jobs maintenus. Les certifications permanentes fixent l'état des PR exactes. |

Poursuivre avec un périmètre défensif OpenTitan épinglé, une famille
sémantique commune sur corpus annoté, puis une calibration d'agents
avec budget et corpus réservés. Les dettes historiques et les refus
des profils locaux restent à la transmission.
