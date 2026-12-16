# Lot 7 — Inventaire avant inférence

Contrat. Séparer modèle annoncé, canal présent, fichiers vérifiés, appel
réussi et admissibilité expérimentale. Le dernier niveau requiert au moins
version identifiable, isolation des dossiers et oracles, contrôle des budgets,
mesure des erreurs et protocole apparié. Aucun appel de génération dans ce lot.
L’inventaire hors ligne vérifie les poids historiques et l’archive du moteur
par taille et SHA-256. Références indépendantes [pilote local](local-agent-pilot-results.md)
et [reproduction 3B](pilotage-representation-opentitan.md). Aucun balayage
des identifiants, aucune lecture de secrets ni accès réseau par le script.
En cas de fichier absent, illisible, substitué ou lien symbolique, aucune
qualification de la paire. Ne jamais valider un poids sur son seul nom.

## Observation Cloud du 15 décembre 2026

| Candidat ou canal | Observation | Décision pour le pilote |
|---|---|---|
| Agents Codex | Dix identifiants sélectionnables dans le catalogue de cette session. CLI présente avec sélection du modèle. | Candidats au pilotage uniquement. Confirmer la révision réellement servie, l’absence d’historique, l’isolation des outils et les compteurs avant tout essai. |
| GPT, Claude, Gemini par API | Aucun canal de génération indépendant qualifié lors de ce relevé. | Accès indéterminé. Un abonnement à une interface ne garantit pas une API. |
| Qwen2.5-Coder-0.5B-Instruct Q4_K_M | Poids publics récupérés, 491 400 064 octets, SHA-256 conforme. Archive llama.cpp b13072 vérifiée, exécutable interrogé avec --version. | Matériel logiciel réuni pour un contrôle local du protocole. Aucun chargement de modèle ni génération. |
| Qwen2.5-Coder-3B-Instruct Q4_K_M | Métadonnées HTTP de la révision historique disponibles, 2 104 932 800 octets annoncés, au-delà de l’espace libre observé. | Poids non récupérés. Une empreinte annoncée à distance ne valide pas les octets. |
| Qwen autour de 8B et autres compacts ou intermédiaires | Aucun déploiement vérifié. | Conserver ces candidats pour la sélection ultérieure. |

Le catalogue d'agents est éphémère. Le relevé n'établit aucune équivalence
avec les références API. Les serveurs locaux historiques n'ont pas fourni
de catalogue sur les ports 19331 et 19333 au moment du contrôle. Ces
observations ne prouvent aucune indisponibilité générale. Ne pas utiliser
un agent ayant vu les oracles ou disposant du dépôt de développement
comme participant à une évaluation en aveugle.

## Reproduire sans lancer d'agent

Depuis la racine, fournir uniquement les fichiers déjà obtenus. Les liens
de reproduction ci-dessus donnent les révisions et empreintes. Le logiciel
fonctionne aussi sans ces options et distingue alors les entrées non fournies.

```sh
python -m scripts.pilot_model_access --runtime "$ARCHIVE" \
  --Qwen2.5-Coder-0.5B-Instruct-Q4_K_M "$PETIT_GGUF" \
  --Qwen2.5-Coder-3B-Instruct-Q4_K_M "$GRAND_GGUF"
```

La sortie JSON v1 est un inventaire. Lire les statuts par fichier et par
paire, même si le processus termine normalement. Les fichiers vérifiés
restent hors dépôt. L’empreinte de l’archive ne garantit pas celle des
bibliothèques chargées. Revérifier les fichiers au moment de l'utilisation.

Avant 7G, refaire le relevé, geler candidats et versions, budgets et critères
de refus. Sur autorisation distincte, tester une consigne neutre en environnement
isolé puis le protocole public. Enregistrer modèle demandé et retourné,
révision, paramètres, comptage des tokens, outils, délai, erreur et coût.
Un modèle sans mécanisme MCP compatible pourra être évalué via un adaptateur
contrôlé et déclaré, ou être classé incompatible avec cette condition.
Conserver les anciennes calibrations Qwen, succès et échecs. Aucun classement
des modèles par capacité à partir du seul catalogue.
