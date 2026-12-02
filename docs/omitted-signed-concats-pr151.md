# PR151 — Compositions de concaténations signées hors capture

Brouillon empilé sur la [#150](https://github.com/Antoine310/scientist_parseur/pull/150). Le multiplicateur CV32E40P épinglé fournit les deux derniers sites d'arguments d'appel du lot PR146.

- Ligne 108, `short_op_c`. Le mux choisit entre un préfixe `mulh_carry_q` et le bit de signe de `op_c_i`. Les 32 positions basses reprennent le mot dans les deux branches.
- Ligne 114, `short_result`. Le décalage arithmétique opère sur une concaténation de 34 bits. Les 32 positions basses reprennent `short_mac[31:0]`. Les deux bits de tête ont chacun une porte AND entre `short_shift_arith` et le bit de signe correspondant. La valeur de remplissage est le bit de tête après cette porte.

Le producteur réutilise la résolution de déclaration, les dispositions packed et la carte des conversions. La concaténation n'admet que deux ou trois opérandes, des copies positionnelles et des AND scalaires démontrés par les types et pointeurs. Les branches du mux et les choix du décalage restent représentés séparément. Le domaine est binaire et local. Les gardes du processeur, la valeur finale et les propriétés intercycles restent ouvertes.

## Jalon initial

Rejeu du producteur sur les artefacts post-fusion #146. Deux sites admis, 66 positions pour les deux branches du mux et 1 088 pour les 32 montants de décalage. La fixture, les tests négatifs, l'oracle indépendant, la simulation, les preuves et la CI restent à valider.
