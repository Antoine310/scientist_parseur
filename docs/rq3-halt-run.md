# 7T — Exécution contrôlée du benchmark 7S

Contrat figé avant tout appel. Conserver les 36 textes de #437, leurs
empreintes, les douze corrigés et les trois vues, sans nouvelle sélection.
Pour chaque modèle, blocs 1a à 6b. Alterner VR et RV selon la parité
du bloc et inverser entre Sol et Terra. Requêtes indépendantes au profil
7O medium, aucune conversation persistante. Lancer F seulement après
contrôle des reçus et de la capacité à noter les résultats ciblés, sans
condition sur le sens des écarts. Mesurer aussi les échecs et abstentions.
Un seul lancement manuel par phase sur le même SHA, sans reprise implicite.

| Phase | Générations | Limite entrée par requête | Limite sortie | Plafond cumulé USD |
|---|---:|---:|---:|---:|
| VR | 48 | 4 096 | 2 048 | 0,55 |
| F | 24 | 110 000 | 2 048 | 3,32 |

Réserver avant chaque génération l'entrée comptée et la sortie maximale.
Les plafonds de phase priment sur la taille individuelle. Les frais réels
du compte ne sont pas observables par le client. Au tarif standard court,
les deux plafonds et 0,198806 USD historiques plus 0,024576 USD de provision
pour le 429 font 4,093382 USD. Au cours de référence BCE du 16 décembre
2026 (1 EUR = 1,0704 USD), environ 3,82 EUR avant frais, 4,59 EUR avec
une hypothèse de TVA de 20 %. Garder la marge sur les 5 EUR. Revalider
prix et change avant déclenchement. Sur erreur, conserver les reçus
publics partiels et rapprocher la réservation sans réessayer.

Évaluer séparément résultat, mécanisme, citations et critère conjoint.
La métrique fonctionnelle requiert résultat et mécanisme. Publier entrée,
sortie, total, latence, coût et paires gagnées ou perdues. Comparer les
deux variantes par niveau sans test de généralisation. La vue R conserve
les annotations manuelles de 7S. Un niveau désigne un scénario de test,
sans présumer une difficulté croissante pour chaque modèle.

## Contrôle opérationnel

Workflow manuel rq3-halt.yaml sur main, environnement rtlprep-rq3.
Vérifier check puis VR, examiner les résultats exportés, puis F.
Conserver l'historique des exécutions. La protection contre les doublons
en dépend. Les mesures publiques contiennent les réponses et compteurs,
les empreintes de requête et les marqueurs de réservation. Une interruption
peut laisser un export partiel ou absent. Aucun secret ni identifiant de
réponse dans cet export. Rétention de 30 jours. Le contrôle de présence
de clé ne confirme pas le crédit ni les limites de débit du compte.
Pour F attendre au moins 65 secondes après chaque réponse du même modèle.
Traiter une réponse comme une donnée non fiable.

Répétition locale sans inférence avec les trois ZIP certifiés #437 et
le checkout officiel épinglé, 48 puis 24 générations synthétiques,
score hors ligne. 205 tests ciblés et actionlint réussis.
