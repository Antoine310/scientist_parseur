# Q3 — Conditions locales sur chemins intermodules

## Contrat et oracles avant implémentation

Conserver tous les chemins #442, sans éliminer de candidat. Relier chaque
affectation intermédiaire à ses bras if et à la qualification temporelle
#440. Pour les NBA sur front, retrouver les alternatives locales #441
où le site est atteint, puis celles où il reste dernier. Conserver les
refus. Une NBA atteinte décale la visibilité de la mise à jour. Ne jamais
additionner les sites pour en déduire une latence en cycles.

Comparer les bras uniquement pour la même instance, le même processus
identifié et le même if qualifié. Signaler les bras opposés sur un chemin
et entre affectations alternatives d'une même paire de ports. Ils sont
incompatibles pour une même évaluation de ce if. Des itérations, événements
ou activations distincts restent possibles. Deux tests de même texte ne
sont pas identiques par construction. Une absence de conflit repéré ne
démontre aucune faisabilité. Les gardes if seules restent partielles.

- CV32E40P, rtl/cv32e40p_aligner.sv. Les écritures de instr_aligned_o
  111 et 123 ont le même RHS mais prennent les bras opposés du test 104.
- CVA6, core/commit_stage.sv. Les deux écritures de csr_wdata_o 356 et
  360 se séparent au test csr_write_fflags_o ligne 355.
- CV32E40P, pc_o → pc_id_o → pc_id_i → pc_ex_o. Attendre les NBA
  if_stage 246 et id_stage 1595, séparées par un raccordement direct.
  Distinguer if_valid && instr_valid de id_valid_o.
- CVA6 RV64, unité VFDSU. ex1_double → vfdsu_ex2_double puis
  vfdsu_ex3_double. ct_vfdsu_prepare.v 766 et ct_vfdsu_srt.v 639,
  ex1_pipedown et ex2_pipedown, ex1_pipe_clk et ex2_pipe_clk distincts
  par nom, sans présumer la relation de phase.
- Réconcilier les longueurs 2 à 4 en utilisant les intervalles des bras
  et les propriétaires natifs. Tester la séparation des instances,
  les refus, les conflits synthétiques et la visibilité sur microcircuit.
