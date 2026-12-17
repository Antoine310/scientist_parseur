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
