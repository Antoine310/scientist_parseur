# Maintien du résultat du diviseur sous contre-pression

Le banc Verilator instancie `cv32e40p_alu_div` épinglé, en largeur 32 et compteur 6, et pilote directement `OutRdy_SI`. Quatre opérations signées et non signées donnent quatre transferts. Les attentes sont de 0, 1, 7 et 9 cycles en FINISH. Les 149 fronts comprennent 17 maintiens vérifiés avec `OutVld_SO=1` et résultat stable alors que les entrées changent. L'oracle calcule les quotients et restes indépendamment.

La preuve SBY/Z3 porte sur le même diviseur isolé, sous reset initial et horloge stable lors des changements de reset. Au front montant, un état FINISH et un consommateur indisponible imposent la conservation de l'état, de la validité et du résultat. Un consommateur disponible ramène le diviseur à IDLE. Deux témoins couvrent le maintien d'un résultat non nul sous changement d'entrée et le transfert. Le mutant d'observation qui masque la validité pendant l'attente produit un contre-exemple. L'attente peut durer, la preuve de sécurité locale ne fixe pas de borne sur la disponibilité du consommateur.

La première élaboration formelle avec liaison positionnelle reliait incorrectement des ports entre les deux frontends. Le câblage final est nommé. Le rejeu VCD rapproche aussi les signaux du moniteur et du module adaptateur. Le contrat local ne mesure pas un blocage réellement atteint sur `ex_ready` dans le cœur entier.

Deux tests Python ciblés, un rejeu Verilator, une preuve inductive, deux couvertures et un contre-exemple réussissent en Cloud.
