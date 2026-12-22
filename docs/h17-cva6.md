# H17 · Que reste-t-il du gain intermodule à fichiers identiques ?

Parent #543, c6859ddac88fd041f0a6c3de33dfe4ed29495f6b. Analyse exploratoire
hors ligne, après lecture des résultats. Aucune inférence H17.

## Ce que les résultats antérieurs établissent

Dans [H11](h11-cva6.md) A livrait les fichiers entiers trouvés par une
recherche lexicale. D résolvait déjà le conducteur et le récepteur par
symbole et ne livrait que des extraits, gardes et relations. Les 98,90 %
de tokens totaux économisés avec 11 succès contre 12 décrivent ces deux
chaînes de traitement. Attribuer ce nombre au seul encodage serait erroné.
Face au voisinage lexical B, D réussissait 11 cas contre 9. Dans
[H12](h12-cva6.md) D économisait 28,73 % des tokens totaux face au
ciblage par processus à 12/12 des deux côtés. Cela soutient l'étude de
la recherche, avec des contextes sélectionnés. [H16](h16-cva6.md)
mesurait une autre tâche et un autre périmètre.

## Contrôle à périmètre commun

On reprend les 12 questions, les paramètres de fichiers et le format de
réponse H11. Pour chaque lot de fichiers on sérialise **tous** les
enregistrements de ports du parent, faits et décisions des instances
correspondantes du rapport rq-nba-decisions (signal_context_v3). On
utilise les [tables H15](h15-cva6.md), sans filtrage interne par question.
Les informations proviennent de l'élaboration globale CVA6 épinglée et
des références peuvent rester externes. Le périmètre de livraison est
commun. L'extraction n'est pas une élaboration autonome de quelques fichiers.
La représentation est réversible au niveau de ce rapport. Elle ne contient
pas tous les rapports du moteur et sa fidélité à tout le RTL reste ouverte.

1. **Original**. Les 12 messages A sont reproduits à l'octet et au token
   près selon le plan local H11. Cinq ensembles de fichiers. Le parent
   branche le récepteur, mais aucun ensemble ne fournit la définition de
   ce dernier. La question demande la valeur à son entrée.
2. **Récepteur inclus**. Ajouter des deux côtés le fichier de définition
   du récepteur nommé dans la question. Ne retirer aucun fichier. Neuf
   ensembles. Les questions restent inchangées et ne demandent donc pas
   de calculer le comportement interne du récepteur.
3. **Union**. Livrer les neuf fichiers de l'union à chaque question, sans
   même sélectionner les fichiers par signal. Une seule vue par format.
   Contrôle de volume uniquement. Les entrées A dépassent 124 000 tokens
   locaux, au-delà du plafond de 110 000 retenu dans H11. Pas de troncature.

## Entrées locales cl100k_base

Consignes, noms et légende compris. Chaque question compte une fois,
chaque contexte est recompté. Aucun coût de construction ou de sortie.
Le comptage A local de 556 825 diffère du comptage fournisseur de 552 887.
Une économie positive désigne une réduction de tokens face au RTL numéroté.

| Périmètre | RTL numéroté | Tables | Économie cumulée | Médiane des économies par question | Tables plus courtes |
|---|---:|---:|---:|---:|---:|
| Original | 556 825 | 399 442 | 28,26 % | 4,23 % | 11/12 |
| Récepteur inclus | 643 116 | 490 964 | 23,66 % | 5,35 % | 8/12 |
| Union | 1 492 093 | 1 000 321 | 32,96 % | 32,96 % | 12/12 |

| Net | Original RTL | Original tables | Avec récepteur RTL | Avec récepteur tables |
|---|---:|---:|---:|---:|
| flu_ready_ex_id | 35583 | 35849 | 39712 | 39880 |
| pc_commit | 47344 | 41218 | 54790 | 51306 |
| lsu_commit_trans_id | 32464 | 30377 | 41717 | 40684 |
| frm_csr_id_issue_ex | 73739 | 37125 | 82992 | 47432 |
| mxr_csr_ex | 73738 | 37124 | 82991 | 47431 |
| debug_mode | 73730 | 37116 | 79546 | 40113 |
| halt_csr_ctrl | 73734 | 37120 | 76681 | 40259 |
| halt_ctrl | 29298 | 28702 | 35419 | 33524 |
| flush_tlb_ctrl_ex | 29299 | 28703 | 38552 | 39010 |
| flush_ctrl_ex | 29297 | 28701 | 38550 | 39008 |
| set_pc_ctrl_pcgen | 29291 | 28695 | 36737 | 38783 |
| dcache_flush_ctrl_cache | 29308 | 28712 | 35429 | 33534 |

### Sensibilité au mélange des questions et à la numérotation

Quatre cas partagent le grand fichier csr_regfile.sv. Ils contribuent
à 93,06 % des tokens économisés dans le périmètre original et 96,60 %
avec récepteur. Ce découpage est fait après mesure, sans supprimer ces
cas du bilan principal. Hors de ces quatre cas, la réduction cumulée
tombe à 4,17 % en original et 1,61 % avec récepteur. Les douze cas
ne sont pas douze réplications indépendantes.

Pour contrôler le poids des numéros, comparer séparément les corps sans
question, noms de fichiers conservés, légende des tables incluse. Avec le
récepteur, 569 051 tokens de RTL sans numéros contre 488 011 de tables.
Hors CSR, 284 659 contre 313 729. Les tables coûtent **10,21 % de plus**
sur ces huit cas, et sont plus longues sur chacun. Cette variante change
l'accès aux citations. Aucune conclusion de qualité sur cette base.

## Contrôles et limites

Le constructeur vérifie sur les sources épinglées la correspondance
entre instances et fichiers, les SHA des messages A, les origines physiques
et l'égalité des octets canoniques après reconstruction. Le code est
volontairement limité à ces instances uniques. L'audit séparé sélectionne
par provenance physique, vérifie les contenus décodés et les empreintes des
messages F, puis confronte les symboles et sites aux clés H11. Dans
chaque périmètre, 24/24 branchements et 12/12 écritures attendues
restent localisables. Un port peut avoir
plusieurs écritures. L'audit ne prédit pas laquelle gagne et ne lit pas
la valeur de l'oracle pour y répondre. Les 36 repères ne garantissent
ni la suffisance du contexte, ni la réponse, ni une preuve CPU.
Le rapport commun aux deux contrôles peut présenter des omissions.

Reprendre P, R et RANKS de H14. Le plan est indépendant du corrigé.

```sh
python -m scripts.h17_scopes "$P" "$R" "$RANKS" > /tmp/plan-h17.json
cmp /tmp/plan-h17.json benchmarks/h17/plan.json
python -m scripts.h17_audit "$P" "$R"
python -m pytest -q tests/test_h11.py tests/test_h14.py tests/test_h15.py tests/test_h17.py
```

## Décision proposée pour O8 et O9

Séparer trois questions. Le codage sans perte se mesure à faits constants
(E contre F). La fidélité de la livraison face aux sources exige un
inventaire indépendant. L'utilité des liens pour le modèle demande un
témoin conservant exactement le même RTL et ajoutant uniquement un index
global de connexions, sans désigner le chemin demandé. Mesurer aussi
l'usage des liens pour retrouver de l'information, en comparant navigation
lexicale ou AST et navigation guidée par graphe sur le même dépôt, avec
accès aux sources et budgets communs. S'inspirer des travaux HDLxGraph
sans présumer le transfert de leurs résultats.

Avant une dépense, figer de nouveaux cas demandant un effet **après**
le port d'entrée, des cas à plusieurs frontières et des témoins locaux.
Séparer les familles CSR et hors CSR, inclure des renommages et contrôles
négatifs. Mesurer réponses justifiées, erreurs, abstentions, entrées,
sorties, latence, construction amortie et reprises. Garder H11 comme
développement. O9 reste conditionnel à des inversions de classement
répliquées à qualité comparable face à la meilleure stratégie fixe.
