# O8-G13–G15 — Témoin RTL par blocs R1b

Préenregistrement avant mesure. Conserver intégralement les conditions
R0–R4 de #496. Comparer les messages R1b aux mêmes 14 consultations,
avec le même texte de question, la même numérotation et le même guide RTL.
R1b ne voit que les fichiers et les derniers noms d'instances demandés.
Il ignore les noms des ports, les expressions, les réponses, les coordonnées
des oracles, le graphe et les résultats de l'élaboration.

- #497 reconnaître des blocs candidats par lexèmes sur le banc. Garder les
  collisions de noms. Livrer toutes les lignes physiques des instanciations
  simples, y compris paramètres et ports non demandés. Dédupliquer les
  lignes communes. Pas de repli implicite sur les fichiers entiers.
- #498 transférer aux six questions CPU sur les manifestes épinglés.
- #499 contrôler séparément la présence des lignes manuelles dans les bons
  blocs, comparer le coût des messages et les intersections admissibles
  à 2 048 et 8 192 tokens. Conserver les échecs et les ambiguïtés.

Le périmètre couvre les expressions directement raccordées. Aucune
recherche de déclarations transitives, d'influence ou de comportement.
La présence de la ligne est nécessaire pour la citation, elle ne garantit
ni l'identité hiérarchique ni une réponse exacte. La taille des blocs,
le nombre d'instances et le corpus varient ensemble. Aucune conclusion
causale sur la hiérarchie. Préserver la réserve H et les dettes A–K.
Aucune inférence ni décision de routage.

## #497 · O8-G13 — Sélectionner les instanciations par lexèmes sur le banc

Base #496 af1209c12d94cc98c262416c83382302eecd8d8b. Huit consultations de 95 à 152 tokens sur quatre questions répétées. R1b conserve les lignes physiques et les homonymes sans utiliser les ports ni résoudre les chemins. Première exécution locale bloquée par un PYTHONPATH incomplet puis réussie avec pyslang 12.1.0.

Validation locale, actionlint et pytest (4747 passed, 10 skipped in 17.56s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Transférer le témoin syntaxique aux deux CPU.

## Reproduction du témoin CPU

Depuis les rapports et racines du workflow cva6-compressed-decoder,
utiliser le bloc Compare experimental port representations offline.
Pour produire un message isolé sans son corrigé, employer par exemple

```sh
python -m scripts.cpu_blocks reports upstream_cv32e40p_hierarchy upstream_cva6_core --emit cva6-rv64 mixed > message.txt
```

Le script consulte uniquement les empreintes des fichiers dans le reçu
rq-nba-decisions. Il lit le RTL épinglé, applique le filtre lexical R1,
puis cherche une suite de lexèmes type, paramètres facultatifs, instance,
liste parenthésée et point-virgule. Les lignes sont numérotées comme en R1.
Le filtrage par dernier nom peut retenir du code inactif ou des homonymes.
Une ligne peut contenir du texte adjacent. Ni expansion de macros, ni
résolution des tableaux ou des déclarations multiples. Les diagnostics
lexicaux sont conservés. Une liste vide signifie une recherche infructueuse.

## #498 · O8-G14 — Transférer la sélection de blocs aux deux CPU épinglés

Base #497 30599ee5fd708a8bab83d2b42d7d2e1439c26dfd. Six messages R1b de 645 à 4 945 tokens. Un bloc candidat pour chaque nom demandé et aucun diagnostic lexical sur les fichiers filtrés. La sélection ignore les chemins parents et ne démontre pas une dépendance fonctionnelle.

Validation locale, actionlint et pytest (4748 passed, 10 skipped in 16.87s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier les citations et réconcilier les budgets appariés.
