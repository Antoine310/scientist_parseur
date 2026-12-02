# PR148 — Conversions de sélection dans les arguments hors capture

Ce brouillon dépend de la [#147](https://github.com/Antoine310/scientist_parseur/pull/147). Le contrat part des sept reçus d'arguments d'appel PR146. Deux sites présentent un appel intrinsèque direct sur une sélection fixe. Les cinq autres restent visibles avec leur refus, notamment le décalage arithmétique qui contient un appel imbriqué au site mult 312.

| Site CV32E40P épinglé | RHS local | Résultat positionnel |
|---|---|---|
| id_stage 661 | `$unsigned(operand_b_fw_id[4:0])` | Bits 0–4 copiés, bits locaux 5–31 à zéro |
| mult 302 | `$signed(dot_short_op_b[1])` | Lane packed 1, bits 0–16 copiés, bit de signe 16 répété jusqu'à la destination 31 |

L'identité part du rejeu PR146 et des déclarations exactes. Seuls `$signed` et `$unsigned` intrinsèques, une sélection entière fixe à un niveau, un ou deux nœuds de conversion et des types intégraux bornés sont admis. La carte est composée après chaque étape en appliquant les règles de largeur et de signe existantes. Une extension dont la signature change au même nœud est refusée faute de preuve suffisante. Les résultats décrivent les positions au site et les zéros imposés par la conversion. La faisabilité des gardes, la valeur finale et les états X/Z restent à vérifier.

## Jalon initial

Rejeu Python sur l'AST, l'index et le graphe archivés de la #146, avec deux candidats, cinq refus, 37 paires de positions et 27 zéros locaux. Les cinq vecteurs d'expression imbriqués, le pattern structuré et les cibles refusées restent au registre, notamment `PR146-OMISSION-SEMANTICS-01`.

## Validations

Le runner élabore une fixture et vérifie aussi le cœur épinglé. Il compare le rapport frère PR146 sur la même référence lorsqu'il est disponible. L'oracle compare l'identité des deux sites, les sélections et conversions, et toutes les 131 104 entrées binaires locales des deux formes par corpus. La fixture exerce une branche englobante, les deux signes, la lane opposée et un appel imbriqué refusé. Verilator et cocotb vérifient 1 024 vecteurs et 2 048 sorties. Z3 confronte deux modèles binaires à des formules indépendantes et fournit trois témoins pour les mutants de signe, de zéro et de lane. L'oracle statique est appliqué au RTL officiel. La simulation et le formel couvrent respectivement la fixture et les modèles locaux.

```bash
python -m pytest -q tests/test_omitted_selected_cast_pr148.py
python -m pytest -q
python -m scripts.run_omitted_selected_cast_pr148 --out reports/pr148
python -m scripts.prove_omitted_selected_cast_pr148 --out reports/pr148-formal
```
