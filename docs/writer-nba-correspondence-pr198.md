# Correspondance locale entre dernière écriture DECODE et mise à jour NBA

Le contrat combine les scénarios de dernière écriture directe de #196 avec les sites et les événements du registre #197. La jointure exige les mêmes identités nominales D et Q, l'état DECODE avant le front montant, le reset inactif et l'égalité de chacun des 26 signaux du scénario avec sa lecture juste avant le front. Elle confronte ensuite la valeur prédite par le modèle, le D avant le front et le Q observé après la mise à jour. Le reçu conserve les pointeurs distincts du dernier site modélisé et de l'affectation NBA ligne 1449.

Le banc Verilator 5.040 rejoint DECODE par horloge après un reset pour chacun des six essais. Il pilote les ports du véritable contrôleur épinglé et observe ses signaux sans forcer le registre ni les conditions internes. L'oracle fixe les valeurs attendues en deux états, les sites source et les valeurs finales.

| Scénario | Dernier site selon le modèle | D avant le front et Q après la mise à jour |
| --- | ---: | ---: |
| Instruction non valide | 285 | 5 |
| fence.i | 589 | 8 |
| fence.i en pas à pas | 701 | 13 |
| Erreur de données avec erreur de fetch | 460 | 9 |
| ecall | 583 | 8 |
| Instruction non valide, ready à zéro | Refus de la jointure | 5 |

Le dernier essai a la même valeur de D et de Q que le premier. Le reçu refuse pourtant la jointure car `id_ready_i` diffère de la prémisse de #196. Le banc observe les valeurs et les événements. L'ordre des écritures combinatoires reste une prédiction du modèle #196. Les races, les lectures X/Z, l'atteignabilité dans le CPU complet et le graphe historique restent hors contrat.

Empreinte de la comparaison `243b8dfff46795ad9be1fc4bb73d77040271e7ab1de81715b543c717e66d1629`. Six tests ciblés et 3 783 tests Python réussis, dix ignorés. La fixture formelle d'échantillonnage de #197 est conservée. Le nouveau jalon est un rapprochement entre modèle et observations dirigées.
