# PR181 — Relations syntaxiques entre sites d'écriture observés

Le rapport relie les paires non ordonnées du même signal selon l'ascendance de la #178. Si les deux sites appartiennent à deux branches d'un même `if` ou de deux items distincts d'un même `case`, il cite le pointeur du contrôle partagé. Sinon, lorsque la première divergence est dans une liste d'instructions, il rapporte le premier site selon les indices de cette liste et sous la condition que les deux sites s'exécutent. Une ascendance refusée, des processus différents et un ordre non prouvé ont des statuts explicites.

Les 70 sites observés de `ctrl_fsm_ns` donnent **2 415 paires**. L'oracle indépendant confirme 2 213 paires dans des branches distinctes d'un même contrôle et 202 paires dont l'ordre syntaxique est vérifiable si les deux sites s'exécutent. Le seul site de `csr_op_o` ne forme aucune paire. Les sites 627 et 1004 du contrôleur appartiennent à deux items du même `case`. L'empreinte normalisée des 2 415 paires est `fb25ea3050098439a8d967955420c6dc7bb7c2a4b2b2c4229d3020d91a850fed`.

Le rejeu Cloud et les cinq tests ciblés réussissent. Ce jalon traite l'ascendance structurelle du RTL élaboré. La possibilité d'atteindre les sites, la priorité effectivement prise et la valeur au cycle restent à établir. Le catalogue des admissions ne reçoit aucun nouveau site dans ce jalon. CI et contre-audit à constater.
