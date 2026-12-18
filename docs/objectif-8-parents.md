# O8-F/G · Recherche des parents directs

## Protocole gelé avant interrogation

1. F3 · Banc original de développement, huit fichiers SystemVerilog, un
   module par fichier, deux valeurs du paramètre TAG de fabric. Même copie
   matérialisée pour tous les bras. Ni processeur ni réserve finale.
2. F4 · Pour chacun des huit types, demander les types parents directs
   distincts. Figer les sites manuellement et vérifier la hiérarchie active
   via un autre élaborateur. Deux oracles séparés, toutes les branches
   syntaxiques après développement des macros et instances actives. Les
   deux profils partagent les mêmes sites textuels, sans indépendance.
3. F5 · Livrer tout le RTL puis seulement les fichiers contenant le mot
   exact. Pour le témoin lexical, un fichier candidat par module, exclure
   la définition propre sur ce banc sans récursion. Garder commentaires
   et chaînes. Le texte brut est un témoin de contexte sans prédiction.
4. F6 · RTLPrep instances_of et hdl-kgraph who_instantiates sur les mêmes
   octets. Conserver réponses natives et projection des noms distincts,
   rejeter troncature et dérive. Un résultat vide est une observation
   de recherche, jamais une preuve d'absence. Révision externe de F1.
5. F7 · Pour chaque oracle, publier intersections, omissions, ajouts et
   égalités par question. Séparer six cibles stables et deux sensibles à
   la configuration. Mesurer cl100k_base sur requête commune, réponses
   natives et projections. Compter la construction séparément, trois
   essais par profil dans des dossiers neufs, ordre alterné. Garder
   les écarts de périmètre et tous les résultats défavorables.

Aucune génération, aucun diagnostic fonctionnel. Budget de collecte de 500
lignes pour le graphe externe, 50 pour RTLPrep, au-delà des sites du banc.
Le coût des projections exclut le travail du client pour les produire.

## #474 · O8-F3 — Figer le corpus commun de recherche structurelle

Base #473 23256ab55613a173433dc57ce6af7ebd510995f9. Huit fichiers, deux configurations. Seul le défaut TAG du sommet change. Premier lancement local sans le chemin Python épinglé écarté pour collecte réduite, puis réexécution complète. Ce banc original est public et distinct de la future réserve.

Validation locale, actionlint et pytest (4686 passed, 10 skipped in 16.31s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Figer les deux oracles et vérifier les instances actives indépendamment.
