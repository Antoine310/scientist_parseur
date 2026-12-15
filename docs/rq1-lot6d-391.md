# Lots 6D à 6G — Fidélité des constructions RTL

## 6D — Oracle avant projection

Geler les 21771 affectations RV64 et 4169 CV32E40P de #379, adaptateurs
compris. Vérifier la suite ordonnée de tous les tokens syntaxiques contre
la tranche contiguë du lexer physique #388, sans trivia. Utiliser les
coordonnées du premier et dernier token inclus, vérifier séparément les
bornes des deux opérandes et le symbole = ou <= contre isNonBlocking.
Exiger le départ de chaque opérande élaboré à la position syntaxique.
Refuser les formes composées, temporisées et sans syntaxe exploitable.
Une fixture à opérandes inversés doit changer l'empreinte. Une altération
des sources doit bloquer la mesure. La graphie = ne distingue pas à elle
seule une affectation continue d'une écriture procédurale bloquante.

Exécuter scripts.check_rq_native_writes avec les manifestes, les deux
racines CV32E40P et CVA6, la référence #379 et une sortie neuve. L'archive
rtlprep-rq-native-writes conserve l'ordinal par instance, les coordonnées
[fichier, ligne, colonne] de #379 et le SHA-256 de la liste des graphies
JSON compacte. Slang fournit syntaxe et élaboration. La lecture lexicale
séparée reprend #388, y compris la différence de diagnostic NewlineEOF
en lecture directe documentée dans sa certification.

RV64 donne 18287 signes = et 1357 signes <= qualifiés. Restent 1286
absences de syntaxe, 25 formes composées, 106 origines d'opérande non
concordantes, 278 bornes non physiques et 432 suites non identiques.
CV32E40P donne 3370 signes = et 430 signes <=, 358 absences de syntaxe
et 11 origines non concordantes. Seul le premier motif est retenu.
Les bornes rendent le texte récupérable avec le checkout. Ni la valeur
des opérandes ni l'identité de chaque symbole ne sont prouvées.

## 6E — Oracle des alternatives

Geler les 2625 if, 3919 ternaires et 234 case RV64, puis les 665, 316
et 132 correspondants CV32E40P. Exiger une séquence physique complète,
les deux branches en ordre lexical si présentes, la garde et l'origine
élaborée dans la plage correspondante. Sur case, conserver chaque liste
d'étiquettes et le défaut à sa position écrite, vérifier le mode de
comparaison et unique, unique0 ou priority. Contrôler une fixture avec
défaut intercalé et plusieurs étiquettes. Ne déduire aucune priorité
globale des écritures ni l'exclusivité effective du seul qualificatif.

Même protocole avec scripts.check_rq_native_branches et l'archive
rtlprep-rq-native-branches. Une liste d'étiquettes vide indique le
défaut. Les débuts élaborés doivent appartenir aux intervalles rapportés.
RV64 retrouve 2477 if, 3758 ternaires et 210 case. Parmi les 333 refus,
292 bornes non physiques et 41 suites non identiques. CV32E40P retrouve
659 if, 316 ternaires et 128 case, avec 10 suites non identiques.

## 6F — Oracle de temporalité structurelle

Sur 1162 processus et 982 événements RV64, le parcours exploratoire des
corps de processus retrouve 981 événements et 8950 affectations par
identité d'objet. Garder hors relation les objets non retrouvés.
CV32E40P a 127 processus et 120 événements. Vérifier mot-clé, polarité,
expression et séquences physiques. Pour les deux extrémités qualifiées
d'une relation vérifier l'inclusion des plages indépendamment des
identités Slang. Tester deux fronts opposés et une affectation continue
hors processus. Les fronts ne démontrent ni reset, ni cycle d'exécution.

Exécuter scripts.check_rq_native_processes comme #391 en ajoutant le
répertoire #391 avant la sortie. Dans rtlprep-rq-native-processes,
relations contient les paires [ordinal enfant, ordinal processus ou null]
par instance. Null signifie non relié par ce parcours. Les 268 assertions
concurrentes RV64 classées comme processus par Slang restent hors contrat.

| Cœur | Processus qualifiés | Événements qualifiés | Événements liés puis inclus physiquement | Affectations liées puis incluses physiquement |
| --- | ---: | ---: | ---: | ---: |
| RV64 | 733/1162 | 704/982 | 981 puis 404 | 8950 puis 6574 |
| CV32E40P | 126/127 | 120/120 | 120 puis 120 | 2758 puis 1570 |

L'inclusion physique exige deux extrémités qualifiées. Ces relations
ne s'ajoutent pas au dénominateur des visites. Simulation locale Verilator
5.040 --binary --timing sur la fixture de tests/test_native_processes.py.
Départ a=1, clk=0, rst_n=1. À une unité de chaque changement vérifier y
après montée clk, descente puis montée rst_n, descente puis montée clk,
passage de a à 0, enfin descente puis montée clk. Les sept lectures
donnent 1,0,0,0,1,1,0 comme prévu. Aucune extrapolation au processeur.
