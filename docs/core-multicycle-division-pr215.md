# Divisions et restes multi-cycles sur le cœur CV32E40P

Deux programmes RV32M couvrent la division et le reste signés et non signés, le diviseur nul et le débordement signé de `0x80000000 / -1`. Chaque programme écrit cinq résultats vers la RAM du banc. Les profils direct et avec attentes rejouent les deux images identiques. L'oracle dirigé fixe les résultats, puis l'émulateur externe épinglé #214 les reconstruit indépendamment.

Le banc observe le vrai sous-module `cv32e40p_alu_div` du cœur. Il conserve l'état courant et l'état après le front, la validité d'entrée, la validité de sortie, la disponibilité du consommateur, l'opération et le résultat. Les réceptions en IDLE, progressions en DIVIDE et transferts en FINISH sont vérifiés séparément. La latence observée de 31 à 33 cycles désigne uniquement les cycles en DIVIDE. Aucun des vingt paquets n'a rencontré de blocage en FINISH dans ces essais.

Les quatre essais concordent sur vingt transferts du diviseur et 680 fronts de mesure. Le moteur ISA externe exécute 28 pas et dix écritures et concorde avec les quatre profils de bus. Les résultats sont des observations locales du chemin de calcul. La concurrence et la contre-pression explicite à la sortie du diviseur, ainsi que l'observation architecturale de retrait, restent des dettes.

Deux tests ciblés et 3 826 tests Python réussissent, dix sont ignorés. Les quarante essais hérités ont été rejoués sur la même compilation.
