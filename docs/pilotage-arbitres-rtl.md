# Lot OpenTitan et comparaison avec le RTL

Le lot repart de la [#279 certifiée](https://github.com/Antoine310/scientist_parseur/pull/279#issuecomment-7554461549).
Les trois formats accompagnaient les mêmes faits dans ce pilote.
Les vues factorisées réduisaient les tokens d'entrée et les
réponses exactes avec leurs citations. Les trois questions
d'abstention recevaient une réponse dans chaque condition.
La section 0.1 de la [feuille de route v1.1](roadmap-pilotage-2026-12-08.md)
guide le protocole suivant.

| Contrat | Axe et dette | Critère préenregistré |
| --- | --- | --- |
| Catalogue des arbitres | C1/F1/H1, `FUT-OT-01`, `FUT-EVIDENCE-BRIDGE-01` | Consulter six observations, trois preuves et trois couvertures typées. Vérifier les 12 pointeurs et les hypothèses par profil dans les ZIP certifiés. Le modèle muté reste un contrôle négatif. |
| Corpus OpenTitan et références RTL | I1/G4, `PR16-BENCH-01`, `FUT-AGENT-01` | Préparer des tâches à partir des sources, avec réponses et supports séparés. Comparer les sources épinglées, leur sélection textuelle et les fiches sourcées. |
| Pilote apparié | I1/K1, `FUT-AGENT-01` | Comparer les vues sur le même modèle calibré avec budgets communs et conservation des sorties. Rapporter exactitude, citations, abstention et tokens séparément. |

## Gel des preuves OpenTitan à exposer

- Simulation `#277`, head `14a4fb2dc138bd77323b237bdd970ceb7af0456e`.
  Archive `16290719949`, CI `48315395682`. Le reçu oriente vers
  les six profils et les 663 vecteurs.
- Formel `#278`, head `d3301b2f91b0e3631cf7f55adf53ece136b1de83`.
  Archive `16292382685`, CI `48315681833`. Trois inductions et
  trois témoins pour N=3, 5 et 8. La preuve porte sur les entrées
  binaires et le reset au premier front échantillonné.
- L'oracle de ce transfert croise les reçus, les journaux
  archivés, les empreintes des traces et les blobs officiels.
  Le ZIP est lu hors ligne. Les analyses et preuves déjà
  certifiées sont réutilisées. Les refus doivent laisser le
  catalogue absent. La CI ajoute les contrôles au job MCP
  existant et préserve les 50 jobs.

## Catalogue candidat OpenTitan

La commande ci-dessous reconstruit les fiches et résout les 12
pointeurs. Les SHA des deux ZIP et les révisions d'origine sont
fixés dans le producteur.

```bash
python -m scripts.build_opentitan_evidence \
  --source-root "$OPENTITAN_CHECKOUT" \
  --simulation "$PR277_ZIP" --formal "$PR278_ZIP" \
  --out /tmp/opentitan-catalog.json
python -m rtlprep mcp --evidence-catalog /tmp/opentitan-catalog.json
```

Le principal fait temporel relie l'état de recherche aux événements
du port. Un grant avance le curseur. Un candidat bloqué détermine
la prochaine position tant que l'arbitre voit une sélection valide.
Les trois preuves supposent le reset au premier front, avec entrées
binaires. L'index et le payload en l'absence de requêtes restent
hors contrat. Les trois couvertures attestent l'existence de
trajectoires. Le mutant BMC reste identifiable dans l'archive.

## Corpus et modalités figés avant le pilote

Sept questions publiques sont gelées avec leur oracle. Quatre
demandent de composer des étapes du PPC. Les modalités disposent
des faits nécessaires à ces quatre questions. Un cas interroge le
délai d'un périphérique absent du périmètre. Deux cas testent une
disponibilité asymétrique. Le RTL décrit la donnée implémentée à
requête nulle, tandis que les preuves la laissent hors contrat.
Le catalogue contient les résultats d'induction sur les trois
profils. Les deux cas asymétriques ont des oracles par modalité.

Le RTL de référence conserve les deux unités SystemVerilog
`prim_arbiter_ppc.sv` et `prim_leading_one_ppc.sv` au même SHA,
avec lignes numérotées. Les questions portent sur leur logique
binaire, à N explicite, DW=8 et EnDataPort=1. Elles ne demandent
pas le contenu du package utilitaire ni des macros d'assertion.
La sélection textuelle est fixée avant préparation. Elle garde
les lignes contenant les identifiants de port, de masque ou de
sélection ainsi que leurs deux voisines de chaque côté. Les
omissions et ancres de citation sont mesurables. Le troisième
contexte ne sélectionne que les trois fiches d'induction du PPC.

Le juge ne transmet ni les réponses, ni les classes de tâches,
ni les intervalles annotés au modèle. Une citation RTL doit
appartenir à une ligne livrée, et couvrir au moins une ligne de
chaque intervalle exigé. Une citation de preuve doit porter l'ID
exact du profil. La granularité de citation est propre à chaque
source. Les scores rapportent séparément les quatre tâches communes
et les contrôles de disponibilité. Le corpus ne constitue pas un
test final indépendant.

## Gel de l'exécution 3B

L'exécution reprend la calibration 8/8 de la #279, le même
GGUF Q4_K_M et llama.cpp b13072 sur CPU. Les couples question
et modalité sont mélangés avec la graine 282. La température
est nulle, la limite d'entrée est de 6 000 tokens et la
sortie de 128. Chaque requête repart sans cache de prompt.

L'exactitude se calcule sur la valeur entière attendue ou
sur une abstention attendue selon la modalité. L'étayage
exige aussi toutes les références préenregistrées et aucune
citation hors support. Les refus, interruptions, sorties mal
formées et réponses injustifiées restent visibles. Le rapport
distingue les quatre tâches communes des trois contrôles de
disponibilité. Les réponses aux sept tâches restent publiques.

## Résultat apparié du pilote

Les 21 essais ont abouti. Les comptes d'entrée proviennent du
serveur, avec habillage de conversation et cache désactivé.

| Modalité | Tâches communes exactes | Tâches communes exactes et étayées | Tokens d'entrée sur 7 essais |
| --- | ---: | ---: | ---: |
| RTL complet | 3/4 | 0/4 | 25 315 |
| Sélection lexicale | 3/4 | 0/4 | 19 204 |
| Fiches de preuve | 3/4 | 0/4 | 11 448 |

Le modèle donne l'indice 0 dans les trois modalités pour le
cas d'un cycle sans requête après le grant de l'indice 0.
L'oracle attend l'indice 3 car le curseur conserve sa
position. Les citations vérifiables restent un objectif
ouvert. Dans l'essai de rétention avec la vue preuve, le
modèle associe par exemple l'identifiant du reçu et celui
de l'archive dans une chaîne que le barème ne reconnaît pas.
Les deux vues RTL citent chacune une ligne alors que l'oracle
exige les trois groupes de support. Le barème gelé est conservé.

Sur les six essais où l'information attendue est indisponible
dans la modalité donnée, le modèle répond six fois. Les vues
RTL trouvent le payload implémenté à requête nulle. La vue
preuves trouve les trois profils d'induction. Les résultats
de ces contrôles sont rapportés séparément des tâches
communes car les modalités livrent des informations différentes.

Les données brutes et les paramètres sont dans le [dossier du
pilote](../benchmarks/runs/opentitan-rtl-pr282/campaign.json).
La capacité de composition du modèle et la qualité des citations sont à examiner
sur un corpus distinct. Ce pilote public sur un modèle et une
répétition montre une réduction d'entrée, avec l'exactitude
des quatre tâches communes inchangée dans cette expérience.

```bash
python -m scripts.prepare_opentitan_arbiter_tasks \
  --source-root "$OPENTITAN_CHECKOUT" --out /tmp/rtl-ppc-tasks
python -m scripts.check_opentitan_model_campaign \
  --packets /tmp/rtl-ppc-tasks \
  --campaign benchmarks/runs/opentitan-rtl-pr282/campaign.json \
  --out /tmp/rtl-ppc-scores.json
```

Le rejeu Python restitue les scores à partir des 21 sorties,
sans relancer le LLM. Le runner d'inférence reprend le serveur
local, le GGUF et les budgets du contrat #279.

Les axes C/F/H gagnent des preuves OpenTitan sourcées et I1
dispose désormais de références RTL et recherche. Les dettes
A–K de la [revue du lot précédent](pilotage-representation-opentitan.md#revue-ak-après-les-dix-brouillons)
restent au registre. L'étude suivante peut calibrer la
citation et l'abstention en isolant leur format, puis utiliser
un corpus qui n'a servi ni à l'ajustement ni à ce pilote.
