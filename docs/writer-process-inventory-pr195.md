# PR195 — Inventaire direct du processus combinatoire du contrôleur

Le contrat rapproche l'AST brut et le relevé source indépendant dans le bloc `AlwaysComb` de `cv32e40p_controller`. Le parcours vérifie les formes d'instruction reconnues, les 373 affectations bloquantes et l'identité de chaque base de stockage. Un appel opaque, une cible non résolue ou une écriture partielle de la cible fait sortir du contrat. Le bloc continu du décodeur est conservé comme refus explicite.

Le blob de référence est `d1c86d6c849e0cc4f41899f0db091866a1ed69ff`. L'oracle trouve 70 sites directs de `ctrl_fsm_ns` dans le processus. Un site précède le case extérieur et 69 appartiennent à ses bras, dont 20 dans DECODE. Le rapport cite ces sites et leurs bras à partir des pointeurs élaborés. L'empreinte est `f1da431d294a6717b30416383db3b65c3b9f8f59750364c26930b540adeacef9`.

Le périmètre couvre une déclaration cible dans un processus. Les priorités effectives, les écritures hors de ce processus et la valeur observée au cycle restent à établir. Ce jalon d'inventaire n'ajoute pas d'observations dynamiques ni de preuve solveur. Sept tests ciblés et le rejeu Cloud passent. CI et contre-audit à constater.
