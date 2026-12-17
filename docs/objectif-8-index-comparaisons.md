# O8-I et O8-F · Coûts et comparaisons externes

## Contrat préalable du lot

Base #468. Conserver les deux instantanés NBA et les douze requêtes Q6
intégrales, avec les SHA des réponses du parcours initial avant compléments.
Mesurer l'index de consultation, de la lecture du fichier déjà produit
à SignalContext puis PortPaths. Exclure élaboration, fabrication de
l'instantané, démarrage de Python, réseau, transport et inférence.

- I1 · Six processus Linux neufs par architecture, en alternant les
  architectures. Temps mural par phase et pic RSS cumulatif du processus,
  taille du fichier, identités des ports et arcs inverses. Publier chaque
  échantillon et la médiane. Aucun vidage du cache disque.
- I2 · Dans chaque processus, rotation des six questions afin que chacune
  commence une fois. Premier appel puis deuxième passage dans le même ordre.
  Chronométrer la collecte et la sérialisation des réponses, contrôler
  ensuite les empreintes Q6. Ne pas attribuer une variation à un cache
  particulier. Aucun seuil de performance en CI.
- I3 · Pour les préfixes de 1, 2, 4 et 6 questions, comparer un modèle de
  reconstruction à chaque question à une construction mutualisée. Associer
  à chaque question son coût à froid mesuré. Rapporter séparément les
  mesures et les estimations. Pas de mise à jour incrémentale sans oracle
  de reconstruction ni de réutilisation entre deux instantanés.
- F1 · Épingler hdl-kgraph 7b77bab5, examiner le protocole hors ligne et
  qualifier le périmètre réellement exécutable. Conserver corpus, versions,
  dénominateurs et échecs. Aucun lancement d'agent.
- F2 · Vérifier le papier HDLxGraph 2505.15701 et la disponibilité du code,
  des corpus et des dépendances. Distinguer recherche, génération et
  débogage. Préparer les contrôles de comparabilité sans transférer de score.
