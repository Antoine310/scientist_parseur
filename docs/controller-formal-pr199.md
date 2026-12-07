# Preuve ciblée du registre d’état dans le contrôleur épinglé

Le banc formel instancie le module `cv32e40p_controller` du commit `b353438ff469c030c89f6804f3b24a2852880e8b`. Il expose `ctrl_fsm_ns` (D) et `ctrl_fsm_cs` (Q) par lecture hiérarchique. Les deux blobs officiels, le package et le contrôleur, sont passés tels quels à yosys-slang. Seuls le wrapper et les propriétés sont ajoutés.

Le profil fixe `COREV_CLUSTER=0`, `COREV_PULP=0` et `FPU=0`. Sur 64 connexions d'entrée, 51 sont fixées et 13 sont raccordées à 12 ports symboliques du banc. Le même port alimente `clk` et `clk_ungated_i`. Les autres variables libres du profil sont le reset, le fetch, la validité, ready, fence.i, le pas à pas, les erreurs de données et de fetch, ecall, irq et la requête de débogage. La preuve suppose le reset initialement actif et utilise la sémantique binaire du moteur. Le moniteur mémorise D sur le front montant et utilise un indicateur séparé d'échantillon valide depuis le dernier reset.

SBY/Z3 établit par induction que Q vaut RESET avant un premier échantillonnage depuis le reset et vaut la dernière valeur acquise tant que le reset est inactif. Les VCD de couverture établissent trois comportements distincts dans le profil.

- Échantillonnage de DECODE vers DBG_FLUSH après un front montant.
- Maintien de DECODE à horloge basse avec D différent de Q.
- Reset asynchrone de DECODE pendant que l'horloge reste basse.

Le contrôle négatif prend D pour Q dans le moniteur. La transition du véritable module reste identique et BMC trouve un écart. L'oracle relit les VCD à chaque pas SMT et vérifie que le témoin correspond au défaut injecté. Le premier essai local a révélé une entrée de forwarding non raccordée dans le wrapper. Le profil final raccorde explicitement toutes les entrées et le runner refuse un avertissement d'entrée non raccordée ou sans pilote.

Trois tests ciblés et 3 786 tests Python réussis, dix ignorés. Le formel de fixture #197 a également été rejoué. Cette preuve concerne le cône du registre dans le profil déclaré. Les entrées fixées, les autres configurations, les entrées partagées avec le reste du CPU, les X/Z et le timing physique restent des limites du domaine.
