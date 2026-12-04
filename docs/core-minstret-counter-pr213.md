# Accumulation du CSR minstret et inhibition

Sur le cœur épinglé, deux images diffèrent par le masque du `CSRRC` sur `mcountinhibit`. Le premier profil enlève l'inhibition du bit 2. Le témoin exécute la même forme d'instruction avec un masque nul. Chaque image lit ensuite `minstret` et écrit sa valeur à `0x40`. Les profils direct et avec attentes sont rejoués pour chaque image.

Le banc compare l'impulsion `mhpmevent_minstret` et l'inhibition échantillonnées avant le front gated avec le compteur 64 bits après la mise à jour. Le contrat suit les relations d'incrément, de maintien et de reset de `cv32e40p_cs_registers`, lignes 1426–1431, 1463–1476 et 1529. Une écriture directe du compteur sortirait du domaine de l'expérience.

Le premier RTL simulé exposait une limite de l'initialisation du banc. Le reset était déjà bas au démarrage et le clock gate empêchait un front gated durant le reset. Les deux valeurs d'inhibition commençaient alors à zéro dans cette simulation. Le mode #213 crée explicitement un front descendant de reset avant la première horloge. Les modes historiques et leurs journaux sont conservés. Dans les quatre essais finaux l'inhibition initiale est observée à un.

En profil activé, la lecture est associée à la première présentation EX, avec l'impulsion ID enregistrée. Elle présente 4, puis le compteur passe à 5. Les présentations ultérieures de la même adresse CSR valent 5, alors que le store observable transporte 4. Dans le témoin, la lecture et le store valent zéro malgré des impulsions enregistrées. Les 154 fronts concordent avec l'oracle incrémental. Ce contrat lie les observations d'un compteur architectural à son événement RTL sous des conditions déclarées. Une trace de retraite instruction par instruction reste ouverte.

Quatre essais Verilator 5.040 et les trente-six essais hérités passent sur la même compilation. Deux tests ciblés et 3 822 tests Python réussissent, dix sont ignorés.
