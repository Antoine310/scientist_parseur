# PR156 — Sous-inventaire syntaxique des occurrences sans sélection

Ce jalon reprend la population PR102 `no_selection_syntax_in_operands`. Le code répartit les occurrences selon le contexte procédural et les formes de la cible et de l'expression droite. Pour chaque expression droite, il enregistre aussi les nœuds `Conversion` extérieurs et le premier nœud sous cette chaîne. Les pointeurs et les empreintes des reçus lient le rapport au census et au même AST.

| Corpus | Occurrences | Sans conversion extérieure | Une conversion | Deux conversions |
|---|---:|---:|---:|---:|
| ALU | 133 | 99 | 34 | 0 |
| Cœur | 2 594 | 1 308 | 1 271 | 15 |

Dans le cœur, le premier nœud sous la chaîne est un littéral entier dans 1 155 cas, un nom dans 1 061, une opération binaire dans 133, un littéral entier sans taille dans 113, une condition ternaire dans 102 et une autre forme dans 30. L'oracle de distribution a été dérivé du census PR102 et de l'AST archivés dans le run #152. Il couvre aussi l'ALU et la fixture.

La suite Cloud a réussi 8 tests ciblés et 3 501 au total. Le rejeu sur les mêmes entrées compare exactement les rapports PR102 de l'ALU et du cœur. Ce rapport classe la syntaxe. Les valeurs après conversion, les gardes, la portée temporelle et l'influence fonctionnelle restent à établir. Les inventaires historiques et les 18 occurrences du catalogue gardent leurs propres périmètres.
