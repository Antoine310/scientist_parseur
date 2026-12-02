# PR153 — Réconciliation des cinq cibles historiques refusées

Ce brouillon s'appuie sur la [#152](https://github.com/Antoine310/scientist_parseur/pull/152), qui vérifie l'union des 13 omissions de la porte historique. Les cinq autres sites prioritaires du census gardent leur statut de refus historique.

| Site CSR | Évidence existante | Positions |
|---|---|---:|
| 999 | Champ `dcsr_n.ebreakm` réconcilié par PR107 | 1 |
| 1002 | Champ `dcsr_n.stepie` réconcilié par PR107 | 1 |
| 1006 | Champ `dcsr_n.step` réconcilié par PR107 | 1 |
| 1272 | Candidat NBA PR108 pour `gen_trigger_regs.tmatch_control_exec_q` | 1 |
| 1273 | Candidats NBA PR108 pour `gen_trigger_regs.tmatch_value_q` | 32 |

La jointure vérifie les empreintes des mêmes entrées, les pointeurs AST, l'instance, le contexte et la source. Pour les deux sites NBA, elle vérifie également la cible et l'ordinal natif dans les rapports PR107 et PR108. Les formats natifs des trois enregistrements membres et des 33 positions échantillonnées sont conservés avec le digest de leur ligne d'origine. Le runner vérifie séparément les champs et coordonnées du corpus. Il relit les rapports frères en CI et rejoue les producteurs en mode autonome.

Le résultat est une réconciliation structurelle, avec zéro enregistrement de position nouveau et zéro arête nouvelle. Les formes NBA demeurent des positions échantillonnées locales. Les simulations et preuves PR108 restent exécutées dans la CI existante. Les nouveaux tests couvrent les divergences de jointure, de provenance et de population. La couverture globale, la faisabilité des gardes, la valeur finale, X/Z et la migration du walker restent ouvertes.

Validation Cloud, 9 tests ciblés et 3 477 tests pour la suite complète. Le rejeu natif sur l'élaboration du cœur a retrouvé les cinq sites et les 36 positions. La CI et l'audit du head restent à constater.
