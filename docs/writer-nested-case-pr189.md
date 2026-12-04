# PR189 — Paires d'écritures de FLUSH_WB sous le case interne

Le contrat qualifie les seize paires de FLUSH_WB encore ouvertes dans le catalogue #187. Chacune relie l'écriture initiale de la ligne 285 ou 1022 à l'un des huit sites tardifs 1052, 1063, 1073, 1078, 1082, 1086, 1099 et 1102. Le code du case externe est 9. Le rapport cite séparément les lectures d'erreur de données, d'échec de fetch, d'illégalité, les huit étiquettes du case interne et les lectures terminales de debug.

Lorsque le chemin passe par le `case(1'b1)`, le modèle exige au plus une étiquette vraie parmi les huit lectures binaires. Le sélecteur constant, les huit signaux exacts et le masque du bras sont vérifiés dans l'AST. L'hypothèse reste explicite même lorsque la source indique `unique`. Le site du chemin d'instruction illégale ne lit pas le case interne. Les cas à plusieurs étiquettes vraies sont hors de ce périmètre.

L'oracle indépendant réconcilie les 94 paires ouvertes du catalogue et en conserve 78, toutes dans DECODE. L'empreinte du verdict est `78e1561b717b1ed82604bfd188f1eab6f36bb921d91c04f5d0141c5949e254ef`.

Le banc du vrai contrôleur croise neuf masques d'étiquettes permis et 64 valuations de contexte sous sélection externe forcée. Verilator 5.040 concorde sur 576 stimuli, 4 608 lectures de contrôle et 576 prochaines valeurs. La fixture Yosys SAT vérifie les huit chemins selon des équations séparées sous l'hypothèse de dispatch. Elle détecte un mutant qui retire l'erreur de données des préconditions du chemin illégal, avec `select_i=1`. Cette preuve et ces observations conservent leurs limites locales. L'atteignabilité CPU et les priorités sur les chemins restants restent ouvertes.

Seize tests ciblés et la suite Cloud de 3 754 réussites et dix ignorés passent. Le banc épinglé a été rejoué pour les scénarios hérités. CI et contre-audit à constater.
