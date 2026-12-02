# PR158 — Copies directes de signaux hors capture

L'analyse reprend les occurrences dont le premier nœud sous les conversions de tête est `NamedValue`. Elle admet une copie directe entre deux déclarations exactement résolues. Le type et les bornes déclarées sont identiques, pour un scalaire ou un vecteur packed unidimensionnel `logic` ou `bit`, signé ou non signé, jusqu'à 64 bits. Chaque paire relie les indices déclarés du RHS et de la cible. Une écriture NBA conserve ce statut. Le rapport porte sur l'évaluation locale, avec faisabilité des gardes et influence fonctionnelle non établies.

| Corpus | Occurrences examinées | Copies admises | Refus | Paires |
|---|---:|---:|---:|---:|
| ALU | 43 | 37 | 6 | 867 |
| Cœur | 1 061 | 384 | 677 | 6 702 |

L'oracle indépendant est issu du census et de l'AST archivés en #156. Les 677 refus du cœur conservent leurs raisons. Parmi eux, 252 références RHS ont une déclaration `Parameter` et sortent du contrat de copie de signal. Le rapprochement syntaxique repère 250 localparams directs du package et deux déclarations hors de ce périmètre. Leur valeur fait l'objet d'un contrat séparé.

Validation Cloud, 11 tests ciblés, 3 527 au total, rejeu exact #156, 256 valeurs binaires et 513 vérifications Verilator/cocotb. La fixture exerce une plage signée `[11:4]`, une copie continue, une copie NBA gardée et un refus de conversion de largeur. La CI et l'audit du head restent à constater.
