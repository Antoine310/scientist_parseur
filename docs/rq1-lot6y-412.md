# 6Y — Opérandes écrits sur les refus du corps

Oracle préalable. Geler les 11 et 565 refus du corps #409. Pour chaque affectation dont la syntaxe est disponible, parcourir séparément les deux opérandes et l'opérateur. Contrôler chaque token sur les octets épinglés avec une position physique, un ordre strict et une seule source. Refuser les bornes virtuelles, les collisions, les fragments manquants et les changements de fichier. Vérifier également l'égalité de la séquence avec la syntaxe englobante. Une discontinuité de tokens du lexer doit garder sa propre catégorie.

Le témoin synthétique distingue un flux exact, un token partagé par plusieurs fragments, des tokens intercalés, une fausse colonne et une inversion. Une opération composée conserve son opérateur écrit. Ne pas réinterpréter un += comme un =. L'alignement des opérandes élaborés reste inconnu quand #391 a refusé leur origine. La présence des mots écrits ne modifie ni #401 ni le graphe ni les taux #410.

Les rapports gardent les coordonnées et le texte de chaque token admis. Le contrôle secondaire relit les lignes sans le lexer, reconstruit les positions en octets, vérifie les bornes et publie le bilan de chaque famille de refus. Toute divergence empêche la validation. Le contrôle de provenance partage la syntaxe Slang. Aucune conclusion de valeur ou de temporalité.
