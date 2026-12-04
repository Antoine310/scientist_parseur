# Retard OBI et contre-pression intégrée du diviseur

Les quatre essais Verilator exécutent le même programme sur le cœur épinglé. Un store de 19 à `0x40` précède la division de 19 par 3. Le résultat est écrit à `0x44`. Le banc varie le délai de la première réponse OBI, un ou 64 cycles, avec ou sans le profil historique d'attentes. Les autres réponses conservent leur délai initial.

Dans le profil direct, la division commence au cycle 15 dans les deux essais. La première réponse au cycle 15 permet le transfert du résultat au cycle 47. Décalée au cycle 78, elle coïncide avec le transfert après 31 cycles en FINISH. Les 31 échantillons montrent `OutVld_SO=1`, `OutRdy_SI=0`, `wb_ready_i=0`, `lsu_ready_ex_i=1` et un résultat stable à 6. Le store de signature se produit au cycle suivant. L'expérience ne force aucun signal interne.

Dans le profil avec attentes, la division commence après la première réponse, aux cycles 28 et 91. Aucun maintien en FINISH n'est observé dans ces deux essais. La même signature vaut 6 dans tous les cas. La portée est le contraste dirigé, avec son calendrier d'instructions et de bus. La preuve #217 couvre séparément le diviseur isolé.

Quatre essais Verilator 5.040 et les 44 essais de bus et de traçage antérieurs réussissent sur la même compilation. Deux tests ciblés et 3 830 tests Python réussissent, dix sont ignorés.
