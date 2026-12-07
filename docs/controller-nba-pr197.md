# Horloge, reset et écriture NBA du contrôleur CV32E40P

Le contrat part de l'inventaire #195 et suit les deux signaux nominaux `ctrl_fsm_ns` et `ctrl_fsm_cs` du contrôleur élaboré. Dans le processus `UPDATE_REGS`, le front montant de `clk` échantillonne la valeur de `ctrl_fsm_ns` tant que `rst_n` vaut 1. Le front descendant de `rst_n` et le front montant de `clk` pendant le reset mettent `ctrl_fsm_cs` à `RESET`. Les mises à jour sont non bloquantes. La relation porte sur le processus exact, les entrées binaires définies et les événements source isolés.

## Provenance et refus

L'oracle relit le blob officiel `d1c86d6c849e0cc4f41899f0db091866a1ed69ff` et les pointeurs AST du processus ligne 1433, de la comparaison ligne 1435 et des affectations lignes 1437 et 1449. La largeur nominale est de cinq bits et `RESET` est encodé à zéro. L'empreinte des deux sites de registre est `73645b73e0147a90ce6bb165156ab539f2af44eb527aef7f8f091f428238967f`. L'analyse refuse les événements qualifiés, les égalités de reset hors domaine, les écritures concurrentes recensées, les sites partiels et les formes d'affectation hors contrat. L'ALU produit un rapport vide. Le graphe historique et les résidus précédents gardent leurs dénominateurs.

## Observation et formel

Le banc Verilator 5.040 observe le vrai contrôleur autonome, sans forcer son état. Il compare le D stabilisé avant le front au Q après la mise à jour et journalise huit fronts montants et quatre observations à horloge basse. La trajectoire échantillonne `RESET → BOOT_SET → FIRST_FETCH → DECODE → DECODE → DBG_FLUSH → DBG_TAKEN_IF → DECODE`, puis observe le reset asynchrone et son relâchement. Les ports du contrôleur sont pilotés par le banc. L'atteignabilité dans le CPU complet, les races entre événements, les entrées X/Z et le timing physique restent hors domaine.

La preuve SBY/Z3 porte sur une fixture de registre à cinq bits à reset asynchrone. L'oracle formel utilise des échantillons par bit et un indicateur séparé d'échantillon valide depuis le reset. La preuve inductive réussit, le scénario de couverture atteint une sortie non nulle et la mutation qui supprime l'échantillonnage fournit un contre-exemple. L'échec d'élaboration du premier moniteur à deux événements a été résolu en séparant l'historique synchrone de l'indicateur asynchrone. Les trois résultats de la fixture ne couvrent que le registre abstrait.

Trois tests ciblés et 3 777 tests de la suite Python réussissent, dix sont ignorés. Les sept modes historiques du banc et les quatre configurations de #184 conservent leurs résultats locaux.
