# Opérande d'un consommateur immédiat de load

Le cœur CV32E40P épinglé exécute deux images RV32I à adresse fixe. Le firmware initialise `x3` à 3, stocke 19 à `0x40`, puis recharge ce mot dans `x3`. `ADDI x4,x3,7` suit le load directement ou après deux NOP. Le banc #221 observe les mêmes entrées du mux A et le registre d'opérande EX, sans nouvelle instrumentation ni forçage interne. Le petit interpréteur RV32I #204 calcule indépendamment les trois transactions et la signature 26 à `0x44`.

| Consommateur | Réponse du premier store | Profil | Réponse load | Admission ADDI | Lecture brute | Sélection A | Opérande EX |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| Immédiat | 1 cycle | Direct | 16 | 16 | 3 | WB | 19 |
| Immédiat | 1 cycle | Avec attentes | 30 | 31 | 19 | Registre | 19 |
| Immédiat | 64 cycles | Direct | 79 | 79 | 3 | WB | 19 |
| Immédiat | 64 cycles | Avec attentes | 93 | 93 | 3 | WB | 19 |
| Espacé | 1 cycle | Direct | 16 | 17 | 19 | Registre | 19 |
| Espacé | 1 cycle | Avec attentes | 30 | 39 | 19 | Registre | 19 |
| Espacé | 64 cycles | Direct | 79 | 80 | 19 | Registre | 19 |
| Espacé | 64 cycles | Avec attentes | 93 | 99 | 19 | Registre | 19 |

Le mux sélectionne WB aux trois admissions qui coïncident avec la réponse du load. Le port WB présente `x3` et 19, la banque présente encore 3 et EX mémorise 19. Les cinq autres admissions lisent directement 19. Dans les deux essais directs à réponse retardée, le load attend le grant durant 63 fronts. Le délai de 64 porte sur la réponse du store précédent. Le load reçoit sa propre réponse un front après son grant dans les huit essais.

La provenance est la même que dans #221. Le contrôleur épinglé teste l'autorisation et la correspondance d'adresse WB aux lignes 1400–1408. Le mux A du module ID sélectionne `regfile_wdata_wb_i` à la ligne 620 et l'opérande mémorisé est observé après la NBA. La portée est l'opérande A de ces huit expériences. Les cas où EX et WB correspondent en même temps, les chemins B et C et le retrait architectural restent ouverts.
