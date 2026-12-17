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

## Résultats et consultation

| Configuration | Ports par chemin | Chemins | Avec garde if | Avec NBA sur front | Dont plusieurs NBA |
|---|---:|---:|---:|---:|---:|
| CV32E40P | 2 | 693 | 148 | 49 | 0 |
| CV32E40P | 3 | 617 | 275 | 121 | 0 |
| CV32E40P | 4 | 883 | 674 | 171 | 2 |
| CVA6 RV64 | 2 | 2 191 | 142 | 46 | 0 |
| CVA6 RV64 | 3 | 1 615 | 255 | 83 | 0 |
| CVA6 RV64 | 4 | 1 120 | 271 | 69 | 12 |

Un chemin est compté une seule fois par longueur dans chaque colonne
applicable. Seuls les sites intermédiaires sont annotés. Les catégories
se recouvrent. Parmi les 7 119 chemins, aucun ne présente de bras opposés
entre étapes selon ce critère. En revanche 29 et 36 paires non ordonnées
de sites concurrents sur les mêmes deux ports présentent des bras opposés.
Ces paires sont dédupliquées entre préfixes et longueurs. Aucun refus de
décision NBA rencontré sur ces intermédiaires. Les 148 refus de la #441
restent présents dans les instantanés. Les contrôles par intervalles et
propriétaires partagent l'élaboration d'origine. Les exemples RTL et le
microcircuit sont des contrôles ciblés complémentaires.

Utiliser les instantanés v3 de rtlprep-rq-nba-decisions avec les empreintes
du certificat. L'archive rtlprep-rq-path-conditions contient les résultats
et des exemples consultables. La vue par défaut de la #442 reste inchangée.

```sh
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --paths pc_o --kind port --instance cv32e40p_core.if_stage_i.aligner_i --conditions --depth 4 --limit 7 --offset 7
iverilog -g2012 -o /tmp/probe_path scripts/probe_path_conditions.sv
vvp /tmp/probe_path
```

En MCP ou Python ajouter `conditions=true` (booléen) à rtl_port_paths
ou PortPaths.query et suivre next_offset. Les indices commencent à zéro.
Chaque étape correspond à un élément de via, dans le sens producteur
vers consommateur même en amont. Les clés des bras renvoient aux gardes
de facts dans la même instance. alternatives fournit les autres sites
opposés avec leurs positions, opposite_on_path compare les étapes de la
suite. Les indices reached et last renvoient aux chemins locaux rendus
par rtl_nba_decision pour le même site et instantané. Une écriture atteinte
peut être supplantée. conditional_nba_steps repère les mises à jour différées
possibles. L'absence de cette annotation ne garantit pas la combinatoire.
feasible reste unknown. La portée du contrôle exhaustif s'arrête à quatre
ports dans le sens aval. Les retours amont des deux exemples à deux NBA
sont contrôlés séparément. Les bornes de la #442 restent applicables.

Le microcircuit réduit partage une horloge et utilise deux validations
indépendantes. Six observations après stabilisation montrent notamment
que le second étage reçoit l'ancienne valeur du premier lors d'un front
commun. Ces stimuli ne reproduisent pas les horloges ou le pipeline complet
des deux cœurs. Aucun gain de raisonnement ou de coût mesuré.
