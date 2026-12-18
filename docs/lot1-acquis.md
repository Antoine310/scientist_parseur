# Lot 1 après H17 · Où retrouver un fait RTL ?

Sur les deux cœurs, **chaque affectation de la vue de signal existe déjà dans
la livraison native**. Pour retrouver une écriture interne, commencer par
la livraison native. Pour savoir à quels ports elle se rattache, suivre les
références de la vue de signal. Pour justifier une priorité ou une valeur,
revenir au contrat local et à ses hypothèses.

## Carte depuis la #1

Base [#545](https://github.com/Antoine310/scientist_parseur/pull/545),
[chronologie et résultats négatifs](apres-h17-affectations.md).
Le [registre](lot1-modules.txt) affecte chacun des 285 modules Python directs
de rtlprep à une famille principale, une ligne par famille, noms sans extension.
Ce classement sert à retrouver le code. Les faits eux-mêmes peuvent se recouper.
Les scripts expérimentaux, bancs et archives sont référencés par exemples,
hors de ce dénominateur. Les liens Python sont aussi les points d'entrée
hors ligne. Les noms rtl_ désignent des consultations MCP sur rapports compatibles.
La colonne contrôle distingue un test de contrat d'un oracle indépendant.
Les configurations citées sont des témoins, sans généralisation implicite.

| Famille | Fait et producteur | Configuration témoin | Contrôle disponible | Accès et frontière |
|---|---|---|---|---|
| socle | [Manifeste](../rtlprep/manifest.py), élaboration et diagnostics | counter, manifeste et liste de fichiers | [Contrat d'analyse](../tests/test_analysis.py) | CLI analyze, lint, synth. Une élaboration réussie ne valide pas le comportement. |
| index | [Instances](../rtlprep/index.py), paramètres, [arêtes](../rtlprep/dependencies.py) et expressions | hiérarchie Slang, counter | [Index](../tests/test_index.py), [hiérarchie](../tests/test_hierarchy_pr52.py) | rtl_instance, rtl_trace, rtl_expressions. Même nom dans deux instances ≠ même objet. Une arête ne prouve pas une influence. |
| bits | [Sélections](../rtlprep/bitaccess.py), [coordonnées](../rtlprep/packed_coordinates.py), membres empaquetés | fixtures packed, plages orientées | [Positions attendues](../tests/test_packed_coordinates_pr71.py) | rtl_bit_accesses, rtl_member_evidence. Ne pas additionner accès et bits. Indice dynamique à qualifier. |
| outils | [Simulation](../rtlprep/simulation.py), [formel](../rtlprep/formal.py), [équivalence](../rtlprep/equivalence.py) | designs autorisés, [CSR de laboratoire](../rtlprep/security_lab.py) | [Simulation](../tests/test_simulation.py), [formel](../tests/test_formal.py), [équivalence](../tests/test_equivalence.py) | Python, rtl_validations. Conserver outils, propriétés, bornes et échecs. Une trace ne vaut pas induction. |
| transfert | [Pile de retour](../scripts/run_cva6_ras_behavior.py), [arbitres](../scripts/run_opentitan_arbiter_sim.py) | CVA6 RAS deux entrées 32 bits, primitives OpenTitan | [Modèle de transition](../rtlprep/cva6_ras_reference.py), [oracle arbitre](../scripts/oracle_opentitan_arbiter_sim.py) | Scripts Python. Les blocs isolés ne qualifient ni le cœur RV64 ni tous les paramètres. |
| capture | [Résidus](../rtlprep/residual_audit.py), [occurrences sans sélection](../rtlprep/non_selection_inventory.py) | ALU et cœur CV32E40P historiques | [Inventaire](../tests/test_non_selection_inventory_pr156.py), [réconciliation](../tests/test_residual_audit_pr95.py) | rtl_omission_knowledge, rtl_non_selection_catalog. Garder empreinte et pointeur AST. Une admission locale ne modifie pas le graphe. |
| contrats | [Décalages](../rtlprep/shift_candidates.py), conversions et compositions | motifs bornés de sélections et expressions | [Cas de décalage](../tests/test_shift_candidates_pr112.py), [casts](../tests/test_composed_packed_casts.py) | Python, rtl_knowledge pour les familles publiées. Vérifier largeur, signe et hypothèses avant composition. |
| temps | [Chemins always_ff](../rtlprep/flow.py), [writers](../rtlprep/writer_pair_catalog.py), [transitions](../rtlprep/vector_transitions.py) | counter, contrôleur CV32E40P, vecteurs bornés | [Ordre local](../tests/test_register_flow.py), [vecteurs](../tests/test_vector_transitions.py) | rtl_register_flow, rtl_writer_pair_catalog, rtl_nba_coordinates. Une garde syntaxique ne garantit ni activation ni priorité entre processus. |
| preuves | [Catalogue](../rtlprep/evidence_catalog.py) et [vérification](../rtlprep/evidence_verify.py) | rapports qualifiés par design | [Contrat des preuves](../tests/test_evidence_catalog.py) | rtl_evidence_catalog, rtl_evidence_metric. Une métrique et son rapport ne sont pas deux expériences. |
| mesure | [Recensement indépendant](../rtlprep/completeness_reference.py), [comparaison](../rtlprep/completeness.py) | AST Slang sérialisé, familles v1 | [Partitions](../tests/test_completeness.py), [hiérarchie active](../tests/test_completeness_hierarchy.py) | CLI completeness. Indépendant du moteur mesuré, tributaire du frontal. rtl_coverage décrit seulement les sorties observées. |
| rq | [Population](../rtlprep/rq_population.py), [livraison](../rtlprep/rq_delivery.py) et ancres | prim_count et prim_packer SYNTHESIS, APU autonome | [Contrôle de livraison](../scripts/check_rq_delivery.py), [RQ1-LOC-01](rq1-333-340.md) | rtl_rq_sites, rtl_rq_case_labels. Requalifier les anciens pointeurs après tri. Les sites non évalués restent ouverts. |
| natif | [Recensement](../rtlprep/native_census.py), [affectations et membres](../rtlprep/native_delivery.py), macros | CV32E40P et [CVA6 RV64](rq1-lot5-379.md) | [Vérificateur](../scripts/check_rq_native_delivery.py), [opérateurs](../rtlprep/operator_oracle.py) | rtl_native_sites, rtl_native_compact. Conserver séparément expansions et refus. RV32 reste refusé. |
| ports | [Connexions](../rtlprep/native_crossings.py), [contexte](../rtlprep/signal_context.py), [décisions NBA](../rtlprep/nba_decisions.py) | mêmes cœurs, ports directs | [Chemins](../tests/test_port_paths.py), [contrôle NBA](../scripts/check_nba_decisions.py) | rtl_signal_context, rtl_port_paths. Les champs ajoutés nécessitent leur propre validation. |
| evaluation | [Projections](../rtlprep/representation.py), [tables](../scripts/h15_tables.py), coût et réponses | H14–H17, trois fichiers CVA6 et extensions | [Audit H16](../scripts/h16_audit.py), [sensibilité H17](../scripts/h17_audit.py) | Scripts Python. La réversibilité du rapport sélectionné ne garantit ni celle du RTL ni la qualité des réponses. |

### Retrouver les observations et les preuves derrière le catalogue

- CV32E40P, [démarrage](../scripts/run_core_boot_pr203.py) et [oracle](../scripts/oracle_core_boot_pr203.py).
  Garder programme, configuration et chronologie. Pour [RVFI](../scripts/run_rvfi_observations_pr244.py),
  [comparaison dirigée](../scripts/oracle_rvfi_observations_pr244.py) sur huit trajectoires,
  36 divergences de masques sur 36 opérations mémoire. Retrait architectural non établi.
- [Banque de registres](register-file-port-priority-pr220.md),
  [oracle](../scripts/oracle_register_file_pr220.py). Garder séparés les 6 912
  contrôles dynamiques et l'induction locale sur trois configurations.
- [LSU](../scripts/run_lsu_split_formal_pr235.py), [oracle de découpage](../scripts/oracle_lsu_split_formal_pr235.py)
  et [extension au chevauchement](lsu-overlapped-load-formal-pr236.md).
  Indexer par propriété et hypothèses de réponse mémoire. Ne pas extrapoler à tout le CPU.

## Recoupement mesuré sur les deux configurations élaborées

| Cœur | Affectations natives | Physiques | Expansions | Refus | Physiques aussi dans le contexte | Physiques hors contexte | Références | Sites référencés plusieurs fois |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CV32E40P | 4 169 | 3 800 | 0 | 369 | 2 310 | 1 490 | 2 714 | 327 |
| CVA6 RV64 | 21 771 | 19 644 | 278 | 1 849 | 3 582 | 16 062 | 4 753 | 758 |

Le [contrôle autonome](../scripts/lot1_overlap.py) vérifie les quatre SHA-256,
les schémas, la configuration, la population, les fichiers et leurs empreintes.
Dans ce périmètre seulement, joindre par instance et ordinal. Comparer tous
les champs natifs de chaque affectation référencée. Vérifier dans les deux sens
l'égalité entre faits du contexte et cibles des références readers et writers.
Les accès membres sont exclus des deux comptes d'affectations.

Il y a donc 404 et 1 171 références au-delà de la première par site.
Conserver leurs rôles et leurs ports même si le contenu de l'affectation
est stocké une seule fois. Cette concordance entre rapports apparentés
ne constitue pas un oracle indépendant du RTL. Elle ne vérifie ni les gardes
ajoutées ni la pertinence de chaque lien. Les écritures hors contexte
ne sont pas nécessairement pertinentes pour une question donnée.

### Rejeu sans inférence

Extraire les archives CI rtlprep-rq-native-delivery et rtlprep-rq-nba-decisions
dans deux répertoires contenant chacun cv32e40p.json et cva6-rv64.json.
Copies de travail des campagnes #439 et #500 respectivement. Les empreintes
dans PINS font foi, même si les archives sont régénérées via le
[workflow](../.github/workflows/cva6-compressed-decoder.yml).

```sh
python scripts/lot1_overlap.py reports/rq-native-delivery reports/rq-nba-decisions
python -m pytest -q tests/test_lot1_overlap.py
```

[Lot 2](roadmap-objectifs-8-9.md#huit-lots-après-h17) sur le sous-ensemble
H16 uniquement. Suivre les 374 sites physiques jusqu'au message et traiter
les 91 refus à part. Les 16 062 sites hors contexte du cœur entier ne sont
pas le dénominateur de ce contrôle.
