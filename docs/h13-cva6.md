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
