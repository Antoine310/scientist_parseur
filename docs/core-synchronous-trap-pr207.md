# Exception synchrone et reprise sur le cœur CV32E40P

Le banc exécute deux images RV32I et Zicsr sur le véritable cœur entier, dans les deux profils OBI déjà utilisés. Les images diffèrent par un mot à `0x110`, `ECALL` ou `NOP`. Chaque programme configure `mtvec=0x200` en mode M. Le handler lit `mcause` et `mepc`, écrit les valeurs sur le bus de données, avance `mepc` de quatre octets et exécute `MRET`.

Les deux essais avec `ECALL` écrivent 11 à `0x40` et `0x110` à `0x48`. Ils observent une réponse d'instruction à `0x200` avant la première signature du handler et une réponse à `0x114` après la seconde. La signature de reprise vaut 22 à `0x44`. Les deux témoins `NOP` produisent uniquement la signature à `0x44`, sans réponse issue de la page du handler.

L'oracle architectural interprète les formes d'instruction et les trois CSR du programme. Il fixe le mode M et l'adresse du handler. L'oracle de transitions utilise les branches DECODE, FLUSH_EX, FLUSH_WB et XRET_JUMP du contrôleur épinglé, ainsi que la classification de `MSTATUS`, `MEPC`, `MTVEC` et `MCAUSE` dans le décodeur. Il retrouve cinq passages ordinaires par FLUSH_EX et FLUSH_WB avant le passage par XRET_JUMP, ou un seul passage ordinaire pour le témoin. Le premier essai local avait sous-estimé ces passages en omettant les accès CSR. La vérification finale rapproche toute la suite observée des transitions, avec les accès CSR comptés séparément dans l'oracle.

Les bus et les transitions sont observés. L'événement d'exception et l'adresse de reprise de l'oracle sont rapprochés des signatures et des réponses d'instruction. Un fetch spéculatif peut précéder la reprise. La retraite exacte, les interruptions, la sémantique complète de `mstatus` et la preuve formelle du CPU restent ouvertes.

Quatre essais Verilator 5.040 et les douze essais hérités #203–205 passent sur la même compilation. Trois tests ciblés et 3 810 tests Python réussissent, dix sont ignorés.
