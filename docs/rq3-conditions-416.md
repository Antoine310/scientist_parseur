# 7B — Trois conditions de développement, sans inférence

Oracle avant exécution. Chaque variante de #415 doit produire trois dossiers distincts. A contient uniquement le RTL et les questions. B ajoute les déclarations structurelles issues du recensement. C ajoute les instantanés #401 et #411 et leurs empreintes. L'identité des fichiers partagés est vérifiée octet par octet. Aucun dossier ne doit contenir l'oracle, le banc, les résultats Verilator ou les sorties d'un autre modèle. Fournir à l'agent uniquement son dossier dans un environnement sans accès aux autres variantes, à GitHub ou aux scripts d'évaluation. Les instantanés C sont servis par l'évaluateur via MCP en lecture seule. La disponibilité du RTL original est commune aux trois conditions.

Sur chaque variante, vérifier par MCP la présence des six affectations (trois continues et trois non bloquantes), des deux chemins simples de longueur deux, du bras de reset et de la garde de chargement sur l'écriture de result dans q. Les priorités entre NBA ne sont pas livrées comme prouvées. Le modèle devra citer les lignes du RTL. Les adresses de fin de chemin sont toutes proposées, sans sélection par question.

## Plan expérimental à figer avant les essais

Même modèle, même version, paramètres, consignes, questions, outils communs et plafonds de contexte et de temps. Sessions isolées sans mémoire partagée. Répartir les six permutations ABC, ACB, BAC, BCA, CAB, CBA entre blocs indépendants avant observation. Comparer les résultats appariés par modèle et question, regrouper les variantes apparentées dans la même unité statistique. Le pilote public ne sert ni à estimer un gain généralisable ni à sélectionner le corpus réservé.

Évaluer la valeur finale, le raisonnement, les citations vérifiables, l'abstention et les causalités injustifiées. Conserver les échecs d'intégration, délais dépassés et gains nuls ou négatifs. Compter entrées, sorties, descriptions et appels d'outils, coût et latence, plus construction des représentations à froid et amortie. Rapporter séparément les résultats par catégorie de modèle. Modèles de pointe (GPT, Claude, Gemini et éventuellement le modèle de Codex), intermédiaires et compacts sont tous candidats sans préférence a priori. Aucune version arrêtée, aucune dépense ni exécution d'un modèle.

Les 16 questions × 3 conditions ne constituent pas 48 observations réalisées. L'expérience finale requiert des familles indépendantes et des oracles gelés hors de ce dépôt de développement.
