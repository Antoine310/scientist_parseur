# 7G — Pilote local public, protocole avant génération

Base #423, axes I et K, FUT-AGENT-01 et PR16-BENCH-01. Une question
opérationnelle précède toute généralisation. À budget égal, ajouter l'index
ou les réponses MCP préchargées change-t-il les réponses justifiées sur le
pilote 7A ? L'effet peut être nul ou négatif. Aucun essai sur la réserve 7E.

## Critères et limites fixés

- Candidat CPU local Qwen2.5-Coder-3B-Instruct Q4_K_M et llama.cpp
  b13072 de #279, révision, empreintes et configuration vérifiées. Retenu
  avant observation pour la calibration historique 8/8. Le 0,5B a déjà
  échoué à 3/8 en #250 et reste exclu, comme le deuxième échec de #254.
  Aucun remplacement si la nouvelle calibration échoue.
- Rejouer les huit contrôles #250 sans modifier prompts, ordre, graine 250,
  seuil 7/8 et zéro erreur sur les deux inconnues. Limites 384 tokens
  d'entrée et 48 de sortie. Le changement de transport et le redémarrage
  complet du serveur justifient ce contrôle.
- Après qualification seulement, un bloc public de 48 essais. Ordre BCA
  (bloc 3 de 7F) fixé avant les réponses. Quatre familles de questions sur
  quatre variantes corrélées. Même message utilisateur JSON compact que
  7F avec la consigne 7D et un seul exercice. A donne le RTL, B ajoute
  l'index et C les trois réponses MCP préchargées. Aucun outil interactif.
  Même schéma JSON de sortie pour tous les bras, sans valeur attendue.
- Décodage glouton, graine 250, CPU deux threads, contexte 8 192.
  Limites de 6 000 tokens d'entrée et 192 de sortie par essai, 120 s par
  demande de génération. Maximum 56 demandes locales calibration incluse.
  Aucun appel à un fournisseur, aucune dépense API. Aucune relance
  automatique d'une demande incertaine. Conserver les échecs et troncatures.
- Serveur de confiance neuf par question, répertoire privé temporaire,
  environnement minimal, socket Unix locale, contrôle de restriction réseau,
  aucun outil ou accès au dépôt donné au modèle, aucun partage de cache
  de dialogue. Refuser avant génération si l'identité, le transport ou le
  budget ne sont pas vérifiables. L'exécutable natif doit lire ses poids et
  bibliothèques. Le protocole ne constitue pas un bac à sable pour du code
  arbitraire ou un agent autonome.
- Critère principal conjoint 7D sur 16 cases par condition. Publier aussi
  exactitude finale, cause, écritures, calcul, citations, abstentions,
  erreurs d'intégration, latences et compteurs de tokens. Comparer les
  résultats appariés par question. Le décodage contraint aide à produire
  le format et fait partie du protocole. Aucune inférence de supériorité
  ou d'indépendance statistique sur ce bloc de développement.
