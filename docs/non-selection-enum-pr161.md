# PR161 — Membres enum nommés dans le résidu sans sélection

Le contrat lit les occurrences dont le nœud sous les conversions de tête est `NamedValue` et qui restent ouvertes dans le rapport #160. Il admet une affectation directe dans un signal nommé résolu exactement. La cible et le membre RHS doivent renvoyer à la même définition enum, soit dans un package avec résolution exacte du typedef, soit dans le corps de l'instance propriétaire. La base est `logic[N:0]` non signée, de un à huit bits. Les membres explicites et implicites sont recalculés à partir de la table déclarative puis comparés aux valeurs sérialisées. Le résultat cite la définition et le membre avec leurs pointeurs AST.

| Corpus | Références examinées | Admis | Refus | Coordonnées | Résidu restant |
|---|---:|---:|---:|---:|---:|
| Cœur | 427 | 270 | 157 | 1 386 | 456 |
| ALU | 6 | 4 | 2 | 8 | 48 |

L'oracle figé provient d'un parcours indépendant des types package et des corps d'instance dans l'archive #159. Il vérifie la population, les encodages et les pointeurs des membres. Les références à des signaux enum, les casts, les cibles par sélection de membre, les bases scalaires sérialisées `logic` et les bases de plus de huit bits restent à traiter. Les valeurs sont locales à l'évaluation du RHS. Pour les sites NBA, le rapport conserve leur statut et laisse la garde et la transition effective à établir.

La fixture passe trois contrôles Verilator/cocotb sur un encodage explicite de package, un encodage implicite local et la conservation de la valeur sur l'autre branche. Deux conversions, une base trop large et une référence à un signal enum sont refusées par l'oracle AST. La validation Cloud passe 9 tests ciblés et 3 561 tests Python au total.
