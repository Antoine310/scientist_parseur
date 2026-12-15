# 7F — Répétition hors ligne du pilote public

## Contrat préalable

Axes H, I et K. Dettes FUT-AGENT-01 et PR16-BENCH-01. Base #422.
Hypothèse à vérifier avant toute inférence : on peut présenter une question
à la fois, conserver les 48 cases du plan 7D et détecter une erreur de
distribution ou de reprise sans donner l'oracle au participant.

Le contrôleur de confiance utilise exclusivement les 44 fichiers publics
de #416 et la consigne de #421. Il en vérifie les empreintes avant tout
essai. Un bloc suit l'une des six permutations de A, B et C. Les six blocs
de répétition traversent chaque permutation une fois, sans créer six unités
statistiques indépendantes. Les quatre variantes corrélées de développement
sont exclues de l'évaluation finale. Aucun accès à la réserve 7E.

Pour chaque variante et chaque question, les trois paquets contiennent la
même consigne, le même texte de question et le même RTL. B ajoute l'index.
C ajoute à B les réponses structurées de deux serveurs MCP en lecture seule,
pour les six affectations et les deux extrémités annoncées, indépendamment
de la question. Aucun instantané brut, chemin, autre question, identifiant de
réponse, historique ou résultat de simulation dans l'entrée. Le contrôleur
acquiert ces réponses une fois par variante, en mode statique. La navigation
interactive et la stratégie de choix d'outils ne sont pas évaluées.

Une sonde fixe, sans modèle, renvoie uniquement l'empreinte de son entrée.
Une nouvelle exécution isolée est requise par case. Critères avant succès :
ouverture de fichier et création de socket refusées avant traitement de la
requête, empreinte exacte, un seul journal par bloc, mêmes bornes par bras,
reprise sans répéter une case terminée et refus d'une entrée modifiée.
Le contrôle négatif de bout en bout doit donner 48 réponses hors schéma
au sens de 7D et zéro succès conjoint. Tout incident reste compté.

Mesurer les octets réellement transmis à la sonde, la durée des processus
et le coût d'acquisition des réponses. Distinguer acquisition initiale,
réutilisation et reconstruction. Laisser inconnus les tokens, prix et
latences d'un modèle. La validation porte sur cette sonde seulement.
