# Q6 — Fidélité des faits nécessaires sous plafond

Gel des douze questions publiques et de leurs témoins physiques dans
scripts/evidence_cases.py, avant mesure par question. Six par cœur, avec
des familles liées déjà rencontrées durant le développement. Aucun
échantillon indépendant de généralisation. Les résultats agrégés de #445
sont connus. Ne retirer aucun échec, même sur la vue intégrale.

Par question, même port de départ explicite, parcours aval #445 à quatre
ports, conditions actives, sept préfixes au maximum par page. Comparer
vue intégrale et plafonds 2 048 et 8 192. Vérifier fichiers épinglés,
lignes, port et signal, RHS, opérateur, garde et polarité quand demandés.
Exiger une chaîne ordonnée portant les sites demandés et les liens entre
ports. Une lecture terminale doit être documentée, même si la vue des
chemins ne livre que des sites intermédiaires. Ne jamais fabriquer le
fait en complétant la réponse avec la source de l'oracle.

Séparer présence de faits, fidélité des témoins, chaîne documentée et fin
de pagination. Distinguer une lacune de la vue intégrale d'une perte
sous plafond. Comparer les coûts à la #445 et chronométrer localement
les parcours à chaud sur cinq répétitions dans un ordre tournant, sans
transport ni modèle. Les douze cas sont des tests de récupération, sans
inférence ni jugement de réponse d'un LLM. Conserver les dénominateurs
des 4 890 ports et 7 119 chemins historiques.

## Extension exploratoire après le premier rejeu

V6 ne livre pas le site terminal de npc_d, y compris sans plafond.
Conserver ce résultat dans les trois colonnes principales. Tester en plus
un appel rtl_signal_context détaillé à partir du port destinataire rendu
par le chemin vers i_frontend. Vérifier la clé exacte instance et slot,
le signal et l'appartenance du site aux lecteurs de ce port. Comptabiliser
l'objet des arguments et la réponse structurée en sus du parcours initial
avant de comparer le cumul aux plafonds. Cette sonde utilise le nom du
frontend donné dans la question. Elle ne constitue pas un choix autonome
de modèle ni une modification de la politique de la #445.
