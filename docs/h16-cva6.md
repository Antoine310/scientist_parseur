# H16 · Terra sur les tables réversibles CVA6

Extension différée de [H13](h13-cva6.md), parent #542
381a60ad9790c7c0e15a9df49e4d138a3e8d3588. Seuls les 12 messages F
figés par [H15](h15-cva6.md) ont été envoyés. Les contrôles A (trois fichiers
numérotés), B (RTL ciblé), C (extraits compacts ciblés) et D (hybride ciblé)
sont les observations H13, sans nouvel appel. E (rapport JSON H14) reste
non testé sur modèle. Aucun changement de question, de contexte ou de barème.

gpt-6.1-terra standard medium, sans outils, un appel isolé par question,
dans l'ordre, premier appel inclus. Comptage préalable et registre local
par message. Limites de 20 000 tokens d'entrée et 2 048 de sortie.
Plafond 0,362880 USD aux tarifs de 1 et 5 USD par million. Aucun cache,
renvoi, échec, refus fournisseur ou troncature observé. Coût estimé hors
taxes, facture et solde inconnus. Les 213 568 tokens d'entrée fournisseur
diffèrent du comptage local H15 (213 360).

## Mesure Terra, pilote inclus

C correct, E erreur ou conclusion injustifiée, U omission ou abstention.
Unité de comparaison, la même question sous les cinq vues, F en différé. Frais
de génération estimés hors construction et service distant de recherche.
Raisonnement compris dans la sortie. Médiane par génération en secondes.

| Vue | Entrée | Sortie | Raisonnement | Total | USD | s | C/36 | E | U | Citations /36 | C avec citation /36 | Complètes /12 | Conjoint /12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 289288 | 2772 | 1184 | 292060 | 0.303148 | 5.271 | 36 | 0 | 0 | 36 | 36 | 12 | 12 |
| B | 109936 | 3195 | 1637 | 113131 | 0.125911 | 5.693 | 36 | 0 | 0 | 36 | 36 | 12 | 12 |
| C | 13216 | 6595 | 5824 | 19811 | 0.046191 | 8.8 | 15 | 0 | 21 | 13 | 13 | 1 | 1 |
| D | 101608 | 4037 | 2526 | 105645 | 0.121793 | 5.769 | 34 | 1 | 1 | 36 | 34 | 11 | 11 |
| F | 213568 | 6150 | 5148 | 219718 | 0.244318 | 8.742 | 19 | 0 | 17 | 20 | 18 | 2 | 2 |

Faits corrects sur trois par réponse, ∗ si au moins une citation manque
ou sort des plages retenues.

| N° | Famille | A | B | C | D | F |
|---|---|---:|---:|---:|---:|---:|
| 1 | Q4 | 3 | 3 | 2∗ | 3 | 2∗ |
| 2 | Q4 | 3 | 3 | 0∗ | 3 | 0∗ |
| 3 | Q4 | 3 | 3 | 2∗ | 3 | 3 |
| 4 | Q1 | 3 | 3 | 3 | 3 | 3 |
| 5 | Q2 | 3 | 3 | 1∗ | 1 | 2∗ |
| 6 | Q3 | 3 | 3 | 0∗ | 3 | 0∗ |
| 7 | Q5 | 3 | 3 | 2∗ | 3 | 2∗ |
| 8 | Q6 | 3 | 3 | 1∗ | 3 | 2 |
| 9 | Q7 | 3 | 3 | 1∗ | 3 | 1∗ |
| 10 | Q8 | 3 | 3 | 1∗ | 3 | 1∗ |
| 11 | Q8 | 3 | 3 | 1∗ | 3 | 1∗ |
| 12 | Q9 | 3 | 3 | 1∗ | 3 | 2∗ |

## Interprétation et vérifications

Face à A, F consomme 26,17 % de moins en entrée et 121,86 % de plus en
sortie. Total réduit de 24,77 %, coût estimé réduit de 19,41 %. La baisse
de qualité exclut de conclure à un gain à service égal. Les deux succès
complets traitent du bus de forwarding et de ses branchements. La médiane
de latence inclut la variabilité du service sur deux périodes.

Les réponses F ont été évaluées par le même assistant, vue connue,
sans seconde notation indépendante. Les 17 omissions comprennent les
réponses partielles. Les plages H13 sont appliquées aux sites directs
H14 reconstitués, sans compter une enveloppe de processus comme preuve.
Les citations sont comptées indépendamment de la justesse du contenu.
La présence d'une ligne ne prouve pas qu'elle suffit pour répondre.

* Dix omissions sans intersection directe. Toutes les dix correspondent
  à des faits non résolus. Exemple, la libération au commit de la question
  1 dépend de S243–247. S245 efface issued et manque dans F.
* Sept omissions malgré une intersection. À la question 2, le branchement
  O493 est repéré mais sa connexion est exclue (expression_MemberAccess).
  Le nom de l'instance suggère le dernier producteur. Le texte ne donne
  pas explicitement ce calcul. Même en acceptant ce fait le score serait
  de 20/36 et de 2/12. À la question 6, S270 et S275 donnent l'incrément
  et la valeur suivante mais le registre S313 n'est pas livré. Les trois
  réponses sont nulles. À la question 7, S198 ne fournit pas la mise à
  jour S207. À la question 8, O543 fournit la donnée et O544 manque
  pour la validité. À la question 9, S198 est présent, mais l'effacement
  antérieur S257 manque. Ces constats ne prouvent pas la cause des omissions.
* Question 5, crédit pour 19 dans le scénario retenu malgré la réserve
  sur un autre retour simultané. L'activation du forwarding manque.
  Question 7, O1086 appuie une réponse correcte sur la fréquence mais
  reste hors plage H13. Question 11, la chaîne littérale « null » est une
  abstention. Question 12, v && !e donne 0,0,1,0 sur le domaine binaire.
  L'expression correcte ne suffit pas à restituer l'écriture O544.

La conservation intégrale du rapport ne signifie pas conservation du RTL.
La différence entre F et A peut venir des connaissances manquantes, de
la forme des tables et des conditions d'inférence. Sans observation de E,
on ne peut pas attribuer la différence à la compression. Corpus de
développement, une réalisation par question, aucune preuve CPU globale.

## Reprise

Les réponses et annotations sont dans benchmarks/h16/results.json.
Avec les registres privés et les sources épinglées, exécuter hors ligne

```sh
python -m scripts.h16_audit "$P" "$R" "$D"
python -m pytest -q tests/test_h13.py tests/test_h14.py tests/test_h15.py tests/test_h16.py
```

D contient les répertoires db0F à db11F et leurs comptages count0F à
count11F. Vérification séparée via SQLite en lecture seule des douze
requêtes, empreintes, réponses, compteurs, coûts, identités distinctes
et citations. Aucun registre privé en CI. Les tests publics vérifient les
totaux et relations, sans authentifier une facture ni rejouer le modèle.

Priorité moteur, inventorier par différence avec le RTL les écritures
manquantes, notamment les sélections dynamiques et les mises à jour
séquentielles. Vérifier la provenance et les refus avant toute nouvelle
mesure. Éviter un ajout manuel de lignes guidé par les réponses attendues.
