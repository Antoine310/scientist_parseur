# PR173 — Transferts directs de valeurs enum

Le contrat exige deux noms sans conversion et la même définition enum exacte. Il résout les typedefs de package et les enums locaux du corps d'instance. Les bases `logic` scalaires à codes implicites et les bases packed descendantes jusqu'à 16 bits sont prises en charge. La copie de signal conserve une paire source-cible par position. La constante fournit une valeur et un pointeur vers le membre de déclaration. Les types agrégés restent en refus et les alias de source ou de cible sont refusés.

L'oracle de corpus a été dérivé avant implémentation en suivant les adresses des déclarations et leurs valeurs binaires. Il confirme 32 admissions cœur sur 36 occurrences, soit 24 copies et huit références à un membre, avec 73 paires et huit valeurs. Les quatre refus cœur sont des copies de structures. Les deux copies ALU donnent quatre paires. Les résidus sont de 185 et 16. Les écritures NBA sont représentées au site d'évaluation du RHS et la temporalité reste ouverte.

Sept tests ciblés, huit observations sur deux vecteurs et la preuve Yosys SAT ont réussi. La fixture exerce une copie, un membre de package, un enum scalaire local, une NBA simulée et un refus de structure. La preuve porte sur les sorties combinatoires de la fixture et trouve un témoin du mutant. La CI et l'audit restent à constater.
