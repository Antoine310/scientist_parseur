# PR171 — Multiplexeurs à garde d'égalité comparée

Le contrat compose le comparateur binaire exact de la #170 avec une sélection de branche. La garde est une égalité ou une inégalité directe. Les branches sont des signaux nommés, des littéraux ou des localparams de package résolus. La cible et les branches ont le même type `logic` non signé, scalaire ou packed descendant. Un signal peut être lu à la fois par la garde et par une branche en conservant la même identité. Une écriture aliasant une lecture reste refusée. Le contrat porte sur les affectations bloquantes continues ou dans `AlwaysComb`.

Le rejeu et l'oracle indépendant du résidu #170 admettent 11 sites cœur et un ALU. Ils décrivent 147 et 32 coordonnées de sortie. Les quatre occurrences `trap_addr_mux_o` ont leur propre reçu d'affectation, avec une garde enum et les deux localparams de package prouvés. Les résidus sont de 233 et 24. Les gardes imbriquées, l'ordonnancement des affectations et les priorités intersites restent ouverts.

Les six tests ciblés et les 1 536 contrôles cocotb sur 512 vecteurs réussissent. La preuve SAT porte sur les sorties combinatoires de la fixture et trouve le témoin mutant `select_i = 1`. Une quatrième affectation NBA sert de refus contrôlé. La CI complète et le contre-audit restent à constater.
