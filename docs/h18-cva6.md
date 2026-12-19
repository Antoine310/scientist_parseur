# H18 · Pilote API des vues hybrides sur CVA6

## Plan avant génération

Base [#553](https://github.com/Antoine310/scientist_parseur/pull/553#issuecomment-7866000573).
Comparer le coût et la justesse sur quatre entrées locales difficiles du
CVA6 RV64. Exploration sur données de développement. La réserve du lot 7
reste à part. Ce pilote ne remplace ni O8-J ni la revue indépendante.

Même configuration, consigne H13, trois fichiers sources et un seul tour
par condition. A fournit les fichiers complets numérotés et B reprend
le ciblage thématique par processus H13. G reprend les tables complétées
par le RTL sourcé du [lot 3](lot3-hybride.md). H ajoute à G la règle locale
de priorité du [lot 4](lot4-temporalite.md). Le contexte de chaque vue
est constant sur les quatre cas. Les fichiers d'origine sont communs,
les informations livrées diffèrent. Comparer G à H isole l'ajout de cette
règle. Elle explicite directement la logique visée par les deux derniers cas.

- T1 et T2 reprennent les questions 6 et 9 de H13, pointeur sur trois
  fronts puis retour tardif après flush, avec le barème historique.
- T3 et T4 forment une seule paire contrefactuelle. Le bit d'exception
  du port 3 est inversé. Sur les entrées imposées, la boucle combinatoire
  conserve la dernière écriture admissible à la même adresse. L'extrait
  CVA6 O536–547 a été simulé avec Verilator avant les appels. Un oracle
  à priorité descendante et les attentes manuelles concordent, donnée
  19 puis 25, validité 1 dans les deux cas. Aucun présupposé sur la
  faisabilité des collisions dans le cœur entier.

[Questions et empreintes de l'estimation initiale](../benchmarks/h18/preflight.json).
Ce premier fichier conserve le devis local sans appel payant.
[Protocole, comptages du fournisseur et barème complémentaire](../benchmarks/h18/protocol.json).
Ordre ABGH, BGHA, GHAB, HABG. Un lancement au plus par message, sessions
séparées, sans outil, historique, corrigé, troncature d'entrée ni relance
automatique. Terra 6.1 standard medium. Réserver les entrées mesurées
par le fournisseur et les 2 048 tokens maximum de sortie par appel.
[Tarif standard court](https://developers.openai.com/api/docs/pricing/)
vérifié avant envoi, 1 et 5 USD par million de tokens. Estimation locale
313 340 entrées, comptage fournisseur 313 312, provision 0,477152 USD
sous le plafond cumulé autorisé de 0,60 USD. Verrou, réservation SQLite
avant envoi et arrêt sur dérive ou transport incertain. Aucun avantage
de cache supposé.

### Notation fixée

Trois faits par réponse, notation du contenu sur les textes mélangés par
question avant dévoilement des vues et des coûts. Distinguer correct,
erroné et non résolu. Exiger tous les éléments du fait, y compris les
mécanismes demandés. Une assertion contradictoire est une erreur.
Une abstention ou un fait incomplet reste non résolu. Conserver les
échecs de format et troncatures dans les dénominateurs. Une citation
doit appartenir aux lignes recevables et à celles effectivement présentes
dans la vue. Pour G et H, compter les sites directs et les lignes du
complément source. Une enveloppe de processus seule ne suffit pas.
Rapporter à part les trois faits corrects et le succès conjoint exigeant
aussi les trois citations. Pour le contraste T3–T4 exiger les deux succès.
L'opérateur connaît le barème et peut reconnaître un format malgré le
mélange. Aucune validation tierce. Coût calculé à partir de l'usage
retourné, raisonnement inclus une fois dans la sortie. La latence de
génération exclut comptage, pauses et coût de construction des rapports.

## Résultats sur CVA6 RV64

[Plan figé avant envoi](https://github.com/Antoine310/scientist_parseur/commit/eddcedd3c291fd29606a9b25dabd3d68c33a98b9)
· [16 réponses et mesures](../benchmarks/h18/results.json)
· [Construction des témoins A et B](../scripts/h13_messages.py).

Sur ce pilote, **B répond aux quatre questions avec les citations demandées
et coûte 59,72 % de moins que A**. H résout les deux cas de priorité sur
lesquels G s'abstient en partie. Aucune question n'est résolue uniquement
par RTLPrep. L'économie de H face à A (5,09 %) s'accompagne d'une réponse
complète de moins. G consomme 7,42 % d'entrées de moins que A et revient
7,05 % plus cher en tenant compte des sorties.

Une génération par cellule sur `core/scoreboard.sv` (S), `core/issue_stage.sv` (I)
et `core/issue_read_operands.sv` (O). B utilise le filtre thématique H13
étendu aux processus, constant pour les quatre questions. La sélection des
sources est déjà faite. Les trois fichiers complets de A constituent ici
le RTL brut. La configuration est `cv64a6_imafdc_sv39`.

| Vue | Entrées | Sorties | Dont raisonnement | Total | USD | Latence médiane |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · RTL brut | 96 636 | 591 | 81 | 97 227 | 0,099591 | 3,224 s |
| B · RTL ciblé | 36 852 | 653 | 112 | 37 505 | 0,040117 | 3,213 s |
| G · Tables et complément RTL | 89 468 | 3 429 | 3 157 | 92 897 | 0,106613 | 11,400 s |
| H · G et règle de priorité | 90 356 | 834 | 408 | 91 190 | 0,094526 | 3,417 s |
| Ensemble | 313 312 | 5 507 | 3 758 | 318 819 | 0,340847 | 3,717 s |

16 reçus distincts, 16 réponses au format demandé. Aucune troncature,
relance ou entrée facturée en cache. 0,259153 USD restent inutilisés
sur le plafond de 0,60 USD. Estimation au tarif vérifié sur l'usage
effectivement retourné, hors taxes, génération des vues, localisation
initiale des fichiers et vérification. La facture du compte reste inconnue.

### Qualité et cas limites

Chaque cellule T indique le nombre de faits corrects et cités sur trois.
Les colonnes C, E et U décrivent le contenu seul. La colonne Réfs décompte
les références recevables même lorsque le fait reste incomplet.

| Vue | T1 | T2 | T3 | T4 | C | E | U | Réfs | Succès conjoints |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 3 | 3 | 3 | 3 | 12 | 0 | 0 | 12/12 | 4/4 |
| B | 3 | 3 | 3 | 3 | 12 | 0 | 0 | 12/12 | 4/4 |
| G | 2 | 1 | 0 | 0 | 3 | 0 | 9 | 5/12 | 0/4 |
| H | 3 | 1 | 3 | 3 | 10 | 0 | 2 | 10/12 | 3/4 |

- **T1 · Pointeur de commit.** Valeurs 7, 1 puis 0 après les fronts
  (S275). G laisse le deuxième front vide. H le retrouve alors que la
  règle ajoutée porte sur un autre processus. Une variation sur une
  génération ne permet pas une attribution causale.
- **T2 · Retour tardif.** Sur ces entrées, le flush efface `issued`
  (S254–257). Sans nouvelle émission, S198 rejette l'ancien résultat.
  Après réallocation, le test d'occupation isolé ne discrimine plus les
  générations. Les quatre vues conduisent à cette dernière réponse.
  G et H omettent les deux premiers faits. Elles montrent S257 et S198
  sans restituer directement la garde S254 et la boucle S255. Le
  score mesure ici un manque de réponse, sans erreur affirmative relevée.
- **T3 et T4 · Retours concurrents.** G identifie les ports admissibles et
  les exclusions, mais laisse l'ordre effectif incertain. Les deux autres
  faits restent vides dans chaque cas. O542–544 sont présents sans les
  lignes O536 et O541 du processus et de la boucle. H explicite l'ordre
  croissant et les écritures bloquantes. Le port 2 impose 19, puis le
  port 3 impose 25 quand son exception disparaît. Dans les deux cas la
  validité vaut 1 sans front. Sur cette paire, G donne 2 342 tokens de
  sortie dont 2 212 de raisonnement, H donne 252 dont zéro de raisonnement
  comptabilisé. L'ajout explicite la règle interrogée et la paire partage
  un seul mécanisme. Aucun transfert à un mécanisme inédit n'est établi.

G totalise sept faits vides et deux faits incomplets. Si une liste de
candidats triés suffisait même en l'absence d'ordre d'exécution affirmé,
G atteindrait 5/12 au lieu de 3/12 et resterait à 0/4. Le barème fixé est
conservé. Les 48 faits disposent chacun d'au moins une ligne de référence
recevable dans leur vue. Cela ne garantit ni la présence du contexte de
contrôle ni la fidélité sémantique de la représentation.

### Reproduction et suite

`python -m scripts.h18_score` recalcule sans réseau les ressources, les
citations et les scores à partir des annotations publiées. Les indices
`i` vont de 0 à 3 pour T1 à T4. Les notes de contenu ont été figées sur les
textes mélangés sans étiquette de vue, coût ni citation, puis rapprochées
des mesures. Empreinte SHA-256 du fichier de notation avant rapprochement
`783f8dba95ac5a9533167450853a1ed68523e6a19bce537bbabb588a868f984e`.
La note humaine peut être discutée en relisant les réponses. Le recalcul
ne fournit pas de seconde notation indépendante.

`python -m pytest -q tests/test_h18.py` vérifie le plan, les résultats
gelés et les refus sur données altérées. Le contrôle opérateur
`python -m scripts.h18_replay RAPPORTS RACINE_CVA6 H.txt RANGS REGISTRES`
reconstruit les messages des lots 3 et 4, leurs empreintes, les ancrages
directs et réconcilie les 16 registres privés en lecture d'audit sans
appel API. Les identifiants fournisseur et registres bruts restent privés.

Le prochain contrôle utile consiste à mesurer les gardes et les bornes
de boucle absentes autour des écritures restituées, puis à vérifier la
fidélité et le coût de leur restitution sur des processus indépendants.
Conserver B comme témoin. Aucun changement de la réserve du lot 7, de
la décision sur O9 ou du besoin de mesurer le coût complet en O8-J.
