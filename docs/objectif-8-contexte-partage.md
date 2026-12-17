# Q9 — Mutualiser les informations répétées dans une question

## Contrat antérieur à la mesure

Sur le [témoin Q8](objectif-8-front-unique.md) de la #448, conserver
les 16 questions et leurs quatre présentations. Comparer à C une
nouvelle présentation fixe D, y compris si elle coûte plus cher.
Réunir la provenance identique, les métadonnées communes à un groupe
et les décisions locales adjacentes strictement égales hors slot.
Conserver l'ordre, les répétitions, le statut de chaque réponse,
les refus, la provenance, les prédicats et les priorités. Inclure
les instructions de lecture et les empreintes dans le coût.

Oracle principal, reconstituer octet par octet les messages C de la #448
par deux lecteurs dont un indépendant du producteur. Ensuite déplier
les chemins #444 pour retrouver R. Recompter les entrées complètes avec
cl100k_base et isoler la durée de transformation. Ne transmettre aucune
réponse attendue. Aucune hypothèse de gain pour le raisonnement ou le
coût total. Vérifier les mutations, les collisions et les refus.

## Résultats hors ligne

| 8 questions par circuit | F intégral | T ciblé | R standard | C automatique | D partagé |
|---|---:|---:|---:|---:|---:|
| delta | 3 896 | 3 460 | 66 166 | 56 450 | 46 500 |
| relay | 4 192 | 3 832 | 57 886 | 54 970 | 36 192 |
| Ensemble | 8 088 | 7 292 | 124 052 | 111 420 | 82 692 |

D économise 28 728 tokens d'entrée par rapport à C (25,8 %),
entre 144 et 3 158 par question. D reste 11,34 fois plus volumineux
que T sur ces petits fichiers. Le coût fixe peut entraîner une expansion
sur une réponse isolée, cas couvert par un test. Aucun routage automatique.
Les 16 messages C sont reconstruits exactement par chacun des deux lecteurs.
Le dépliage des chemins par le lecteur #444 retrouve aussi les 16 R.
Les deux lecteurs de D partagent ce dernier outil pour les chemins.
Les 40 réponses de décision hors vue des 16 présentations R/C de relay
de Q7 ont été retrouvées lors du contrôle local de non-régression.

## Format expérimental et limites

shared_context_v1 est une présentation hors ligne de pages JSON de
confiance, sans modification de MCP. Chaque page hérite des trois
identifiants globaux et de métadonnées identiques pour son groupe.
Une décision conserve les slots successifs, même répétés, quand le
reste du contenu canonique est identique. Le condensat couvre le corps
C canonique. Le manifeste contrôle les messages entiers. Ce contrôle
d'intégrité ne garantit ni l'authenticité ni la fidélité au RTL.
Le lecteur limite chaque page à 256 Kio et le corps déplié à 4 Mio.

Reprendre l'environnement Q8 et ses rangs épinglés. Q8 désigne le
répertoire audité de la #448 et OUT un dossier neuf.

```sh
python -m scripts.q9_shared_context "$Q8" "$OUT" "$TGZ"
python -m scripts.audit_q9_shared_context "$Q8" "$OUT" "$TGZ"
```

timing.json mesure en nanosecondes un passage par question, lecture et
sérialisation JSON en mémoire comprises, hors index, accès disque et
tokenisation. Médianes du deuxième passage local de 2,31 ms pour
compacter et 2,12 ms pour restituer. Ces durées sont indicatives.
L'effort de résolution des références pour le modèle reste à mesurer.
