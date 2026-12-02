# PR151 — Compositions de concaténations signées hors capture

Brouillon empilé sur la [#150](https://github.com/Antoine310/scientist_parseur/pull/150). Le multiplicateur CV32E40P épinglé fournit les deux derniers sites d'arguments d'appel du lot PR146.

- Ligne 108, `short_op_c`. Le mux choisit entre un préfixe `mulh_carry_q` et le bit de signe de `op_c_i`. Les 32 positions basses reprennent le mot dans les deux branches.
- Ligne 114, `short_result`. Le décalage arithmétique opère sur une concaténation de 34 bits. Les 32 positions basses reprennent `short_mac[31:0]`. Les deux bits de tête ont chacun une porte AND entre `short_shift_arith` et le bit de signe correspondant. La valeur de remplissage est le bit de tête après cette porte.

Le producteur réutilise la résolution de déclaration, les dispositions packed et la carte des conversions. La concaténation n'admet que deux ou trois opérandes, des copies positionnelles et des AND scalaires démontrés par les types et pointeurs. Les branches du mux et les choix du décalage restent représentés séparément. Le domaine est binaire et local. Les gardes du processeur, la valeur finale et les propriétés intercycles restent ouvertes.

## Jalon initial

Rejeu du producteur sur les artefacts post-fusion #146. Deux sites admis, 66 positions pour les deux branches du mux et 1 088 pour les 32 montants de décalage. La fixture, les tests négatifs, l'oracle indépendant, la simulation, les preuves et la CI restent à valider.

## Validation locale

Les huit tests ciblés et les 3 460 tests de la suite ont réussi. L'oracle de corpus vérifie les 1 154 positions et 1 040 évaluations binaires sur chacun des deux corpus. Le rapport du cœur reproduit exactement les reçus PR146. La fixture admet deux sites et refuse une porte OR. Verilator et cocotb vérifient 4 096 vecteurs et 8 192 sorties. Z3 confronte les deux modèles binaires à des formules indépendantes et fournit trois témoins pour les mutants de préfixe, de signe et de décalage logique. La CI et l'audit du head restent à constater.

```bash
python -m pytest -q tests/test_omitted_signed_concat_pr151.py
python -m pytest -q
python -m scripts.run_omitted_signed_concat_pr151 --out reports/pr151
python -m scripts.prove_omitted_signed_concat_pr151 --out reports/pr151-formal
```
