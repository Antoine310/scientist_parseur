# PR182 — Gardes binaires du case externe du contrôleur

Le contrat qualifie une paire ordonnée de la #181 quand la première affectation est une instruction directe du bloc combinatoire, avant un `case` enum de tête, et la seconde une instruction directe d'un de ses bras. Les préfixes doivent appartenir à un fragment borné d'instructions sans appel opaque ni transfert de contrôle. Le sélecteur nommé et les étiquettes sont résolus vers leurs déclarations. Les cases à motifs et les étiquettes qui se recouvrent font l'objet de refus explicites.

Pour le véritable `cv32e40p_controller`, l'oracle des sources épinglées fixe les huit paires ci-dessous. Le prédicat porte sur la valeur binaire de `ctrl_fsm_cs` au moment d'entrer dans le `case` après l'écriture initiale de la ligne 285. Le bras par défaut est le complément des seize étiquettes parmi les 32 codes binaires sur cinq bits.

| Écriture suivante | Bras | Code binaire en décimal |
| --- | --- | --- |
| 364 | `WAIT_SLEEP` | 3 |
| 396 | `FIRST_FETCH` | 4 |
| 1022 | `FLUSH_WB` | 9 |
| 1121 | `XRET_JUMP` | 10 |
| 1163 | `DBG_WAIT_BRANCH` | 14 |
| 1196 | `DBG_TAKEN_ID` | 11 |
| 1215 | `DBG_TAKEN_IF` | 12 |
| 1260 | `default` | 16 à 31 |

Le rapprochement exhaustif conserve les 202 obligations ordonnées, dont 8 qualifiées et 194 ouvertes. Il y a 23 cas positifs parmi 256 décisions d'appartenance au modèle binaire. L'empreinte des huit paires et de leurs codes est `9acb4b1cf3ed692186b6b1d4e2b3ab1d6f3340545ecef93930318b4aa112b57f`. Les rapprochements #178 et #181 sont liés par leurs empreintes aux mêmes octets élaborés. Le relevé ALU reste vide pour ce contrat.

Un banc externe force les 32 états encodables dans le module épinglé, avec les entrées externes à zéro, et vérifie les 32 lectures de `ctrl_fsm_cs` et les 23 valeurs attendues de `ctrl_fsm_ns` après stabilisation. La valeur finale observée et le modèle d'éligibilité des deux sites sont des résultats distincts. L'atteignabilité des états, les effets de toutes les autres écritures, l'ordre temporel et le comportement X/Z restent à établir. Ce jalon n'ajoute aucune admission au catalogue des RHS ni arête au graphe historique.

Le rejeu Cloud réussit avec Verilator 5.055. Dix-sept tests ciblés passent, dont douze pour ce jalon. Le raisonnement binaire est borné au case, et aucune nouvelle preuve solveur n'est revendiquée. La CI avec Verilator 5.040 et le contre-audit restent à constater.

## Compatibilité du banc avec Verilator 5.040

Le [premier run 47228752148](https://github.com/Antoine310/scientist_parseur/actions/runs/47228752148) a échoué à la compilation du banc et au verdict de CI, avec 48 jobs réussis. Verilator 5.040 repliait cinq entrées constantes avant de vérifier les étiquettes des cases internes, ce qui créait des avertissements de recouvrement. Le banc pilote ces entrées distinctement avec des valeurs nulles vérifiées. Les assertions, les observations attendues et les sources épinglées restent identiques. La CI corrigée et son contre-audit restent à constater.
