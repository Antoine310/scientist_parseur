# Q3 — Événements et écritures consultables

Base #439, instantanés v1 conservés. Construire une vue v2 optionnelle
sur les mêmes 5 892 sites, reliés au processus propriétaire dans la même
instance et population. Accepter une écriture non bloquante conditionnelle
sur événement uniquement pour un processus physique always ou always_ff
avec liste explicite de fronts sur identifiants simples. Vérifier les
tokens, les positions de chaque événement et l'absence de délai ou contrôle
temporel secondaire dans ce fragment. Distinguer always_comb, refus
physiques, absence de propriétaire dans le rapport et formes non traitées.

## Oracles RTL avant développement

- CV32E40P, rtl/cv32e40p_ex_stage.sv ligne 452, posedge clk et negedge
  rst_n séparés par une virgule. Ligne 459, regfile_we_lsu reçoit
  regfile_we_i & ~lsu_err_i par écriture non bloquante sous conditions.
- CVA6, core/controller.sv ligne 265, posedge clk_i ou negedge rst_ni.
  Conserver séparément les écritures de flush_dcache_o lignes 269 et 274.
  Dans core/frontend/frontend.sv ligne 406, npc_d ne doit pas recevoir
  une qualification d'écriture sur front.
- Refuser les dérives de population, de position et de contenu.
  Une affectation différée ou un événement complexe reste hors contrat.
  Vérifier la réversibilité exacte vers v1, les pages et le transport MCP.

Un front figure dans une liste de déclenchement possible. Si le processus
attend cet événement et atteint l'affectation, le RHS est évalué et la mise
à jour planifiée en région NBA. Aucune attribution automatique du rôle
horloge ou reset, aucune garantie de valeur finale, d'exécution ou de
latence en cycles. Aucun nouvel appel de modèle.

## Reproduction et observations

Dans l'archive `rtlprep-rq-process-events`, vérifier les SHA-256 du certificat.
Même API que [Q1–Q2](objectif-8-consultation.md), y compris MCP stdio.
Chaque site détaillé contient désormais `timing`. Les triplets indiquent
front, identifiant simple et slot de l'événement. Les coordonnées du
processus et le fichier permettent de retrouver l'en-tête. Le statut
`edge_nba_if_reached` s'applique au site, sous réserve de ses gardes.

```sh
python -m rtlprep.signal_context cva6-rv64.json "$SHA256" --name dcache_flush_ctrl_cache --detail
python -m scripts.probe_controller_events "$CVA6" cva6-rv64.json "$SHA256"
```

| Statut | CV32E40P | CVA6 |
|---|---:|---:|
| Écriture NBA conditionnelle sur front | 231 | 345 |
| Processus always_comb | 625 | 1 344 |
| Aucun propriétaire dans le rapport | 497 | 1 677 |
| Processus non résolu | 956 | 212 |
| Autre processus | 1 | 0 |
| Contrôle non pris en charge | 0 | 4 |
| Sites distincts de la vue | 2 310 | 3 582 |

Les 576 écritures se répartissent entre 40 et 61 processus respectivement.
La première tentative d'audit supposait à tort un front pour toute NBA
de processus résolu. Le latch clk_en du modèle bhv/cv32e40p_sim_clock_gate.sv
ligne 25 a invalidé cette hypothèse. Il reste classé à part et testé.
Les contrôles relisent directement les en-têtes sur les deux corpus,
vérifient chaque port en détail et reconstruisent v1 octet pour octet.
Le rattachement propriétaire reste tributaire des rapports d'élaboration.

Expérience locale complémentaire avec Icarus 14.0 devel s20260301-1164-g0b15315c1-dirty.
Extraction exacte des lignes 265–276, SHA-256
`9827f1dfce586b29d71be710c8e449499dfddbfbaec2f846d0cd135a5ed88fdb`.
Neuf échantillons conformes après stabilisation, dont assertion asynchrone,
relâchement, montée, descente et changement de donnée entre fronts.
Stimuli imposés, autres entrées de données à zéro. Cette expérience isolée
ne mesure ni l'ordonnancement interne au pas de simulation ni la trace du CPU.
