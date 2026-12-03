# PR174 — Transferts directs sur deux axes packed

Le modèle donne les indices déclarés des deux axes pour une copie de deux signaux `logic` exactement résolus et de même type, ou pour un remplissage binaire direct. Il reprend l'ordre SystemVerilog, l'axe de droite varie le plus vite et chaque axe commence par sa borne de droite. Les copies sont bornées à 1 024 positions et les remplissages, au décodeur de littéraux de 64 bits. Les types unpacked, les conversions, les accès membre et les alias restent ouverts.

Le rejeu indépendant confirme quatre copies cœur à 1 248 paires et six remplissages cœur à 132 coordonnées. Trois accès membre restent en refus. L'ALU donne un remplissage de huit coordonnées. Les résidus sont de 175 et 15 sites. Les sites NBA conservent leur nature locale au RHS. L'ordre des indices et les valeurs ont été vérifiés indépendamment par quotient et reste à partir de la disposition déclarée.

Six tests ciblés, 256 contrôles sur 64 vecteurs et Yosys SAT sur le RTL de la fixture réussissent. La fixture exerce un axe ascendant et un axe descendant à bornes non nulles, les deux valeurs de remplissage et un coin repéré par sa coordonnée. Le mutant basculant ce coin donne `select_i = 1`. Les effets temporels, la couverture du CPU et l'influence fonctionnelle restent à établir. CI et certification à constater.
