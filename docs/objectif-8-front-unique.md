# Q8 — Qualification locale des contrôles à front unique

Référence [Q7](objectif-8-benchmark.md) gelée au commit 18264a7.
Accepter uniquement un reçu natif unique et apparié couvrant exactement
les cinq tokens du contrôle initial avec identifiant simple. Vérifier
le fichier, les positions, le condensat du reçu complet et la polarité.
Conserver les slots, le processus, les refus complexes et les contrôles
secondaires. Rejouer le pilote sans changer les questions ni les oracles.

Oracle de priorité local dérivé de relay.sv avant correction.
Dans capture, pour (take, clear) = 00, 01, 10, 11 les listes ordonnées
de lignes sont [], [4], [3], [3,4]. Dans publish, send donne [] ou [17].
Une liste vide signifie aucune écriture locale sur ce chemin. Le dernier
élément désigne la dernière NBA du processus pour y si le chemin est
suivi. Ni accessibilité, ni arbitrage global, ni preuve de maintien.

## Résultats

L'oracle ccc8a68 précède la modification du moteur. La nouvelle projection
vérifie le reçu complet avant d'en extraire la paire interne. Les slots
et le format des réponses sont conservés. Le mode legacy_pairs_only
est réservé à la reproduction de Q7. Les rapports de processus CV32E40P
et CVA6 restent identiques octet par octet aux témoins locaux de la #440
(231 et 345 sites NBA conditionnés par l'atteinte du site). Les quatre
contrôles CVA6 refusés restent refusés.

Les deux processus de relay livrent trois sites avec front montant de clk
et six chemins locaux conformes aux attentes. Les 8 questions séquentielles
retrouvent les décisions demandées, dans les deux présentations RTLPrep.
La qualification ne couvre pas toute la sémantique du circuit. Les oracles
et traces des 16 questions sont inchangés après simulation Verilator 5.040.

| Entrées relay, cl100k_base | Q7 | Q8 |
|---|---:|---:|
| F intégral | 4 192 | 4 192 |
| T ciblé | 3 832 | 3 832 |
| R standard | 50 520 | 57 886 |
| C automatique | 48 344 | 54 970 |

Les 32 présentations delta et les 16 présentations RTL brut relay sont
inchangées. Sur les deux circuits, 250 852 tokens pour 64 présentations,
234 644 pour 52 messages distincts. Aucune inférence ni estimation de
gain de raisonnement. La répétition des décisions par site constitue
une piste de compaction à vérifier avec reconstruction exacte.

Depuis la racine, reprendre les dépendances épinglées et le répertoire
de sortie Q7 audité du [pilote](objectif-8-benchmark.md). Utiliser un
répertoire Q8 neuf. Le manifeste Q7 est contrôlé par son empreinte.

```sh
python -m scripts.q8_single_edge "$TGZ" "$Q8"
python -m scripts.audit_q8_single_edge "$Q7" "$Q8" "$TGZ"
```
