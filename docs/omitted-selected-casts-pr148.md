# PR148 — Conversions de sélection dans les arguments hors capture

Ce brouillon dépend de la [#147](https://github.com/Antoine310/scientist_parseur/pull/147). Le contrat part des sept reçus d'arguments d'appel PR146. Deux sites présentent un appel intrinsèque direct sur une sélection fixe. Les cinq autres restent visibles avec leur refus, notamment le décalage arithmétique qui contient un appel imbriqué au site mult 312.

| Site CV32E40P épinglé | RHS local | Résultat positionnel |
|---|---|---|
| id_stage 661 | `$unsigned(operand_b_fw_id[4:0])` | Bits 0–4 copiés, bits locaux 5–31 à zéro |
| mult 302 | `$signed(dot_short_op_b[1])` | Lane packed 1, bits 0–16 copiés, bit de signe 16 répété jusqu'à la destination 31 |

L'identité part du rejeu PR146 et des déclarations exactes. Seuls `$signed` et `$unsigned` intrinsèques, une sélection entière fixe à un niveau, un ou deux nœuds de conversion et des types intégraux bornés sont admis. La carte est composée après chaque étape en appliquant les règles de largeur et de signe existantes. Une extension dont la signature change au même nœud est refusée faute de preuve suffisante. Les résultats décrivent les positions au site et les zéros imposés par la conversion. La faisabilité des gardes, la valeur finale et les états X/Z restent à vérifier.

## Jalon initial

Rejeu Python sur l'AST, l'index et le graphe archivés de la #146, avec deux candidats, cinq refus, 37 paires de positions et 27 zéros locaux. Ce contrôle a exercé le producteur sur une référence réelle archivée. L'oracle de corpus séparé, les tests, la simulation, les propriétés Z3 et la CI restent à valider avant certification. Les soustractions, multiplications, sommes et décalages contenant des appels imbriqués restent à traiter.
