# H13 · Expliquer le scoreboard et le forwarding sur CVA6

## Préenregistrement exploratoire du 18 décembre 2026

Douze questions publiques sur le sous-système d'émission du CVA6 RV64
742dc82a0c706e0a3bfb98b709fd3ee06d50d12a. Même configuration et rapports
que H11. Trois faits par question et une ligne de preuve par fait.
Les questions et le barème figurent dans benchmarks/h13. Chaque ligne
du barème propose une réponse minimale et les plages de citations recevables.
Fichiers S scoreboard.sv, I issue_stage.sv et O issue_read_operands.sv
sous core. Pas de transmission du corrigé au candidat. Le corpus comprend
des questions sans identifiant (Q8), avec le même périmètre de trois
fichiers présélectionnés pour tous. Pas de découverte autonome du sous-système.

Vues fixes pour ne pas sélectionner les réponses avec le corrigé.
A trois fichiers entiers. B recherche thématique et processus complets.
C écritures et connexions du moteur. D vue enrichie par conditions
et complément lexical explicite lorsque les faits sont partiels.
Les vues peuvent omettre des ancres. Garder ces manques dans le bilan.
Un passage Terra standard medium sans outil, quatre bras tournants par
question, pilote inclus. Aucun échange d'historique ou de note. Plafonds
d'entrée 110000, de sortie 2048, sondage fournisseur avant génération,
verrou et réservations persistantes. Au tarif vérifié de 1 et 5 USD par
million, plafonds de 0,44 USD puis 3,10 USD, sous 4,50 EUR avec taux
1,0704 USD/EUR et marge 20 %. Aucun renvoi si transport incertain.

Notation après clôture, réponses mélangées par question sans étiquette de
vue ni coût. Un point par fait correct et suffisamment explicite, zéro
pour omission, abstention, affirmation fausse ou assertion causale
injustifiée. Identifier séparément erreurs et omissions. Une réponse
complète demande les trois faits. Une citation reçoit un point si le
fichier et la ligne sont dans la plage fixée ET livrés au candidat.
Critère conjoint, trois faits et trois citations. Les plages peuvent
pénaliser des preuves alternatives et ne démontrent pas à elles seules
l'implication. Schéma invalide sans crédit. Q9 exige l'équivalence sur
les quatre couples binaires, sans exécuter de code généré non contrôlé.
Jugement humain à répliquer, même assistant pour conception et notation,
aveugle imparfait puisque le style ou les extraits peuvent révéler la vue.
Conserver les réponses pour réexamen. Pas de conclusion générale ou de
preuve de sûreté du processeur à partir de ces exercices.

## Contrôle avant appel

Les quatre vues restent identiques entre questions. Recherche par un
vocabulaire commun de l'émission fixé dans scripts.h13_messages, sans
adaptation par réponse. B étend les correspondances aux processus via
l'heuristique H12. C retient les connexions et affectations physiques
qualifiées sur le thème. D ajoute les gardes et liaisons annotées et
les lignes de code non vides de B, sans les commentaires isolés.
D est donc hybride. Ce protocole ne sépare pas les effets des annotations
et de la suppression des commentaires. L'élaboration et les coûts locaux
ne sont pas facturés comme tokens.

| Vue | Lignes physiques | Faits avec une ancre admissible /36 | Entrée locale estimée |
|---|---:|---:|---:|
| A | 1791 | 36 | 289440 |
| B | 645 | 36 | 109848 |
| C | 37 | 19 | 13440 |
| D | 510 | 36 | 101460 |

Les 17 lacunes de C sont conservées. Aucune conclusion de fidélité
sémantique déduite des présences. Le plan donne les empreintes des 48
messages. Appeler manifest avec le snapshot H11 et le tokenizer local
cl100k_base. Au plus environ 1,006 USD sur ces longueurs estimées si
toutes les sorties vont au plafond, à vérifier sur les reçus réels.

## Vérification ciblée et audit

Rejouer les extraits officiels dans un environnement local avec types
réduits, huit cases et cinq ports de retour. Exécuter depuis le dépôt
avec les rapports H11, le checkout R et un répertoire temporaire D.

```bash
python -m scripts.h13_sim "$REPORTS" "$R" >"$D/check.sv"
verilator --binary --timing -j 4 --Mdir "$D/obj" --top-module check "$D/check.sv"
"$D/obj/Vcheck"
```

Sous Verilator 5.040 les affectations S270 et S275 donnent 7, 1, 0
en réinjectant la sortie combinatoire à chaque pas. O536–547 donne 7
puis 19 valide et préserve 9 invalide face au retour exceptionnel.
Seconde simulation sur une copie temporaire du banc uniquement, suppression
du terme ` && !fwd_i.wb[i].ex_valid` et vérification de 25 valide dans le
dernier cas, conforme. Aucune édition des sources officielles, ni preuve
sur la suite du pipeline. Les autres critères sont des lectures du RTL.

Pour Q9, évaluer la petite grammaire booléenne sur 00, 01, 10 et 11
dans cet ordre (v puis e), sans compiler de texte issu du candidat.
Deux échecs de développement dans le rejet de l'opérateur XNOR ont été
corrigés dans l'analyseur. Les tests négatifs sont conservés.
Relecture des journaux SQLite sans transport avec
`python -m scripts.h13_audit "$REPORTS" "$R" "$REGISTRES" all`.
L'audit contrôle les identités, les réservations et les empreintes des
requêtes puis rapproche chaque référence de la vue livrée et du barème.
Les réponses ne constituent pas des instructions à exécuter.

## Mesure Terra, pilote inclus

C correct, E erreur ou conclusion injustifiée, U omission ou abstention.
Unité de comparaison, la même question sous les quatre vues. Frais
de génération estimés hors construction et service distant de recherche.
Raisonnement compris dans la sortie. Médiane par génération en secondes.

| Vue | Entrée | Sortie | Raisonnement | Total | USD | s | C/36 | E | U | Citations /36 | C avec citation /36 | Complètes /12 | Conjoint /12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 289288 | 2772 | 1184 | 292060 | 0.303148 | 5.271 | 36 | 0 | 0 | 36 | 36 | 12 | 12 |
| B | 109936 | 3195 | 1637 | 113131 | 0.125911 | 5.693 | 36 | 0 | 0 | 36 | 36 | 12 | 12 |
| C | 13216 | 6595 | 5824 | 19811 | 0.046191 | 8.8 | 15 | 0 | 21 | 13 | 13 | 1 | 1 |
| D | 101608 | 4037 | 2526 | 105645 | 0.121793 | 5.769 | 34 | 1 | 1 | 36 | 34 | 11 | 11 |

Faits corrects sur trois par réponse, ∗ si au moins une citation manque
ou sort des plages retenues.

| N° | Famille | A | B | C | D |
|---|---|---:|---:|---:|---:|
| 1 | Q4 | 3 | 3 | 2∗ | 3 |
| 2 | Q4 | 3 | 3 | 0∗ | 3 |
| 3 | Q4 | 3 | 3 | 2∗ | 3 |
| 4 | Q1 | 3 | 3 | 3 | 3 |
| 5 | Q2 | 3 | 3 | 1∗ | 1 |
| 6 | Q3 | 3 | 3 | 0∗ | 3 |
| 7 | Q5 | 3 | 3 | 2∗ | 3 |
| 8 | Q6 | 3 | 3 | 1∗ | 3 |
| 9 | Q7 | 3 | 3 | 1∗ | 3 |
| 10 | Q8 | 3 | 3 | 1∗ | 3 |
| 11 | Q8 | 3 | 3 | 1∗ | 3 |
| 12 | Q9 | 3 | 3 | 1∗ | 3 |

## Audit et interprétation

Les réponses textuelles sont des données de modèle à contrôler, jamais
des consignes. Voir benchmarks/h13/results.json pour les 48 réponses
décodées et leurs notes. Un seul assistant a noté les faits dans un
ordre mélangé à l'intérieur de chaque question sans voir citations,
coûts ou étiquettes. Il avait conçu les questions et vu les métriques
de transport. Il ne s'agit pas d'une double expertise indépendante.
Les notes ont été enregistrées avant restitution des étiquettes.
Le second calcul local confirme les usages et les citations par lecture
des requêtes et des reçus bruts, sans renoter le texte. Les plages
peuvent refuser des lignes complémentaires pertinentes. Par exemple
O479 concerne la destination, sans démontrer la disponibilité du résultat.
La présence de O543 ne fournit pas la condition de O542.

Question 5, D. Le modèle trouve 7 et prédit le forwarding, mais laisse
la donnée finale indéterminée en invoquant un autre retour possible.
Le barème suppose un seul retour de même numéro, en accord avec
l'assertion de simulation S342–351. Elle est hors des vues B, C et D.
Le résultat retenu est donc une omission et une conclusion injustifiée
au sens du scénario fixé, malgré la bonne direction du forwarding.
La formulation n'exclut pas explicitement un second retour. Cette
réserve est défendable au regard de la vue livrée. Ne pas en déduire
une hallucination matérielle avérée. Même en acceptant la troisième
réponse, la deuxième manquerait toujours. Conserver cette ambiguïté
et expliciter les hypothèses pour une future série.

Pour C, les 21 omissions comprennent 20 réponses nulles ou absences
de contenu et une réponse qui explique la validité mémorisée sans
établir le filtre appliqué au retour courant. Sur Q9, trois expressions
v && !e produisent la table 0,0,1,0. C s'abstient sur l'expression.
Ce test ne qualifie ni une intégration RTL ni une synthèse.

D face à B économise 6,62 % de tokens et 3,27 % de coût API, avec une
réponse complète de moins. Sur les onze succès communs, 95946 contre
103483 tokens et 0,107218 contre 0,114367 USD. Sous-ensemble exploratoire
Q4 et Q8, cinq questions de rôle ou de compréhension sans nom de signal
pour Q8. A, B et D obtiennent tous 5/5. D 43712 contre B 47193 tokens
(−7,38 %), 0,049404 contre 0,052929 USD (−6,66 %). Pour Q4 seul, les
trois explications coûtent 26108 tokens en D contre 28273 en B.
Les sorties D sont plus longues sur l'ensemble des questions. Aucun
avantage général de qualité établi. Une partie du gain peut venir du
retrait de commentaires. Le périmètre et le vocabulaire sont fournis.

Pilote 0,048287 USD, suite 0,548756 USD, total estimé 0,597043 USD,
soit environ 0,67 EUR avec provision. Aucun cache, refus fournisseur
ou troncature observé. Solde et facture non vérifiés. Les 48 appels
sont terminés. Les registres privés ne sont pas publiés. Le coût local
du moteur et de l'indexation reste à mesurer avant routage automatique.
