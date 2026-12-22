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

## Résultats à questions et témoins fixés

| Vue | Faits présents | Questions avec toutes les chaînes | Pagination terminée | Témoins complets malgré arrêt |
|---|---:|---:|---:|---:|
| Intégrale | 45/46 | 11/12 | 12/12 | 0 |
| 2 048 | 39/46 | 7/12 | 6/12 | 2 |
| 8 192 | 45/46 | 11/12 | 8/12 | 4 |

Les 46 faits sont les couples question et témoin, dédupliqués au sein
d'une question. Les douze questions utilisent sept départs distincts.
La présence de faits sur des chemins différents ne suffit pas à valider
une chaîne demandée. Les critères portent sur des témoins choisis du RTL,
sans prétendre qu'ils constituent l'unique moyen de résoudre le problème.

| Cas | Obligation | Intégrale | 2 048 | 8 192 |
|---|---|---|---|---|
| F1 | fs_off vers le décodeur | oui | oui | oui |
| F2 | Garde de transmission CSR | oui | oui | oui |
| F3 | Retour du forwarding vers ID | oui | oui | oui |
| F4 | Deux bras de l'aligneur | oui | oui | oui |
| F5 | Transfert PC vers ID | oui | oui | oui |
| F6 | Transferts PC vers ID puis EX | oui | manque écriture EX et port de sortie | oui |
| V1 | Acquittement jusqu'au scoreboard | oui | oui | oui |
| V2 | Deux entrées d'arrêt | oui | oui | oui |
| V3 | Deux écritures des flags | oui | manquent les deux écritures | oui |
| V4 | PC vers CSR | oui | manque port CSR | oui |
| V5 | PC vers frontend | oui | manque port frontend | oui |
| V6 | Lecture terminale halt_i dans npc_d | manque lecture | manque lecture | manque lecture |

Cas V6, core/frontend/frontend.sv lignes 405–406. La sonde exploratoire
retrouve dans i_frontend la lecture de halt_i et la garde set_pc_commit_i
pour 680 tokens supplémentaires, soit 1 533 avec le parcours plafonné
et 1 536 avec le témoin intégral. Ce cumul mesuré après coup ne constitue
pas un plafond partagé entre deux outils. Le score principal reste inchangé.
Ne pas confondre une lacune de présentation avec une absence dans le moteur.

Les contrôles relisent les sources épinglées, vérifient les positions
et la suite lexicale de chaque affectation livrée d'intérêt, puis
rapprochent les coûts par appel du registre #445. Les tests négatifs
incluent la perte de lien malgré la présence des faits, le mauvais bras,
le RHS altéré et une lecture issue d'un instantané étranger.
Le corpus ne qualifie ni l'influence fonctionnelle, ni l'atteignabilité,
ni une réponse de modèle. Il n'est pas réservé pour une évaluation aveugle.

## Reproduction et latence

Exécuter scripts.check_path_evidence avec les deux racines RTL épinglées,
les instantanés v3, les résultats #445, l'archive de rangs et un dossier
de sortie neuf. Voir le workflow cva6-compressed-decoder pour les chemins.
L'archive rtlprep-rq-path-evidence contient deux rapports déterministes.
Le profil 0 est le témoin intégral. Les deux fichiers de temps séparés
sont en nanosecondes et varient selon la machine.

Sur le dernier rejeu local, médiane des douze médianes de cinq passages
à chaud, 1,36 ms pour la vue intégrale, 6,95 ms à 2 048 et 2,29 ms à
8 192. Ces durées incluent les tentatives de pages et le comptage actif
sous plafond. Elles excluent le chargement, l'audit hors ligne, l'appel
exploratoire, le transport et toute inférence. Les volumes retournés sont
différents. Ce petit échantillon ne mesure pas un surcoût isolé du tokenizer.
