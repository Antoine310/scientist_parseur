# PR157 — Littéraux binaires de même largeur hors capture

Cette analyse reprend les occurrences dont le premier nœud sous les conversions de tête est `IntegerLiteral`. Elle admet une conversion directe d'un vecteur `bit` non signé de 1 à 64 bits vers `logic` de même largeur, vers une cible nommée et résolue exactement dans la même élaboration. Le résultat donne les coordonnées déclarées et la valeur binaire locale du RHS. Pour une écriture NBA, la valeur décrite est celle du RHS à son évaluation. La faisabilité des gardes et la persistance du résultat restent ouvertes.

| Corpus | Littéraux examinés | Valeurs locales admises | Refus | Coordonnées de valeur |
|---|---:|---:|---:|---:|
| ALU | 31 | 31 | 0 | 64 |
| Cœur | 1 155 | 1 131 | 24 | 1 827 |

Les refus du cœur conservent leurs raisons. Onze conversions ne sont pas directes, sept cibles ne sont pas des noms simples, quatre formes sortent du contrat `bit` vers `logic` non signé et deux changent de largeur. Les empreintes de l'oracle des deux corpus proviennent d'un parcours indépendant du census et de l'AST archivés en #156.

Validation Cloud, 15 tests ciblés, 3 516 dans la suite complète, rejeu exact du sous-inventaire #156 et six contrôles en simulation Verilator/cocotb sur fixture. Le premier rejeu exploratoire refusait le littéral large de la fixture parce que Slang sérialise sa valeur décimale en hexadécimal. Le nouveau canal réutilise le décodeur de radices existant et ajoute des tests hexadécimal et octal. Les autres canaux gardent leurs propres contrats.

Ce jalon ne publie aucune nouvelle arête. Les constantes globales, la portée temporelle, les conversions de largeur ou de signe et les cas X/Z constituent des contrats distincts. La CI et l'audit du head restent à constater.
