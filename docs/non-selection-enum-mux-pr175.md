# PR175 — Multiplexeurs à résultat enum nominal

Le résultat, la cible et les deux branches doivent renvoyer à la même définition enum exacte. La garde est un signal nommé scalaire `logic`. Une branche contient soit un nom de signal résolu, soit un membre de la définition dont la valeur est corroborée. Les typedefs de package et les définitions locales directes sont pris en charge sous le budget établi dans la #173. Le contrat porte sur les affectations bloquantes continues ou dans `AlwaysComb`.

L'oracle indépendant du résidu #174 confirme 13 admissions cœur et 62 coordonnées, aucune occurrence ALU. Douze affectations distinctes sont dans le contrôleur, une dans le décodeur. Les chemins et les deux valeurs de chaque branche sont conservés sans tirer de conclusion sur les transitions de l'automate. Les résidus sont de 162 et 15 sites. Les gardes composées, l'exécution, les priorités et les quatre états restent ouverts.

Les six tests ciblés, huit observations sur quatre vecteurs et la preuve Yosys SAT de la fixture réussissent, avec témoin de mutation. Une affectation NBA reste en refus de contrôle. CI et certification à constater.
