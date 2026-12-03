# PR159 — Valeurs locales des paramètres de package hors capture

L'analyse reprend le lot des références que #158 ne relie pas à des déclarations de signaux de type exact. Le contrat exige une référence directe à un localparam de package, une identité adresse/nom exacte, une cible résolue de même type `logic` non signé et un initialiseur littéral `bit` de même largeur. La valeur de déclaration et les annotations de repliement, lorsqu'elles sont présentes, doivent corroborer la valeur relue dans l'initialiseur.

Sur le cœur, 250 références à `cv32e40p_pkg` sont admises, soit 745 coordonnées de valeur. Deux références à des paramètres d'instance restent en refus explicite. Le sous-inventaire de l'ALU ne contient aucun site de ce lot. Les rapports donnent le package, le nom, l'empreinte de la déclaration dans l'élaboration et les positions de la cible. Ils décrivent la valeur du RHS au site. La faisabilité des gardes et la constance globale restent ouvertes.

Validation Cloud, 11 tests ciblés, 3 538 au total, rejeu exact du rapport frère #158 et six vérifications Verilator/cocotb. La fixture comprend un localparam d'instance homonyme d'un localparam de package. L'oracle de corpus a été extrait indépendamment des identités et initialisateurs de l'archive #156. La CI et l'audit du head restent à constater.
