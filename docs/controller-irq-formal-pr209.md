# Échantillonnage, qualification et priorité des interruptions

SBY prouve les propriétés du vrai module `cv32e40p_int_controller` dans le profil `PULP_SECURE=0`. L'élaboration conserve le package et le module officiels. Les entrées restent symboliques. Le modèle suppose un reset initial actif et l'horloge stable pendant un changement du reset.

Le moniteur vérifie le reset du pending et du bit de sécurité enregistré, leur acquisition au front montant et leur maintien hors front. Il relit aussi le masque `0xffff0888` et les indices machine dans le package épinglé. La requête qualifiée exige un pending local autorisé et l'activation globale machine. Le réveil du module dépend des entrées brutes et du masque fourni au port MIE. L'encodeur est comparé à un ordre indépendant sur les sources autorisées, avec les sources personnalisées 31 à 16, puis 11, 3 et 7. Le contrat porte sur l'identifiant lorsqu'au moins une source est localement autorisée.

La preuve inductive réussit. Trois VCD distincts montrent un pending globalement masqué, la priorité de la source 31 face à la source 11 et un réveil brut sans échantillonnage du pending. Dans ce dernier témoin, le solveur pilote un bit réservé au port MIE du module isolé. Sa faisabilité via le CSR du cœur reste ouverte.

Deux mutants du moniteur produisent les contre-exemples attendus. Le premier omet la qualification globale. Le second inverse l'ordre relatif des sources 3 et 7. Les VCD sont relus contre les signaux du module réel et les valeurs comparées par les mutants. Les acquittements, le clock gate, le sommeil WFI et la priorité entre sources dans le CPU intégré restent à établir séparément.

Un nouveau test ciblé et les six tests des deux expériences CPU précédentes passent. La suite locale intégrale est reprise par la CI.
