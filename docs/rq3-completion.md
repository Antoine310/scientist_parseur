# RQ3 7Q — Compléter la comparaison publique Sol et Terra

## Plan gelé avant les nouveaux appels

Reprendre exactement le [contrat 7O](rq3-standard.md) et les six réponses
du [pilote 7P](https://github.com/Antoine310/scientist_parseur/pull/434#issuecomment-7790327873).
Conserver la question w4-0-B et ses trois bras en tête des 48 observations
par modèle. Seuls les 45 messages suivants de chaque modèle sont à envoyer
pour terminer la série principale, dans leur ordre gelé, Sol puis Terra.
Les enveloppes privées 7P ne sont plus disponibles. Vérifier le ZIP public
par empreinte et rapprocher chaque réponse de son identifiant de message.
Ne jamais reconstituer de faux reçus. Réserve 7E fermée.

Critère principal 7D inchangé, 16 questions par bras par modèle. Rapporter
aussi valeur, cause, écritures, trace, citations, abstentions, absences,
temps et coûts. Préserver les échecs. A = RTL brut, B = représentation
seule, C = les deux. Les 16 questions partagent quatre variantes d'un
même circuit. Ne pas les traiter comme 16 architectures indépendantes.

## Étude exploratoire séparée

Le pilote a révélé une citation supplémentaire (ligne 9) dans trois
réponses sur six. Après les 90 générations seulement, rejouer w4-0-B
deux fois par modèle en ordres BCA puis CAB, messages identiques. Avec
ABC initial, chaque bras occupe chaque position une fois. Mesurer la
stabilité des citations et des résultats fonctionnels, sans ajouter les
12 répétitions aux dénominateurs principaux ni choisir la meilleure
réponse. Cette question est choisie après observation du pilote.
L'ordre et le moment d'exécution restent des facteurs de confusion.

## Dépenses

Tarifs par token et plafonds inchangés. Pour les deux modèles réunis,
90 générations au plus 1,658880 USD, puis 12 au plus 0,221184 USD.
Avec les six réponses initiales estimées à 0,011330 USD, total estimé
maximal 1,891394 USD. Réserver en plus par prudence 0,024576 USD pour
le premier refus Sol non rapproché. Limite de planification de 2 USD
pour les générations, laissant une marge sur les 5 EUR autorisés.
Tarifs à vérifier avant lancement. Change, taxes et frais éventuels
du comptage ne sont pas observables par le client. Aucune garantie
de facture. Aucun essai supplémentaire ou réenvoi automatique.

## Exécution et vérifications

Workflow manuel rq3-completion.yaml sur main, environnement rtlprep-rq3.
Mode check par défaut sans contact fournisseur, puis une seule exécution
complete-1880064000-nUSD. Conserver tous les historiques Actions.
La protection contre la répétition dépend de leur rétention. Les dossiers
SQLite privés sont propres aux phases et éphémères. Les mesures publiques
incluent les textes de réponse non fiables, les empreintes des messages,
les compteurs et les temps. La présence d'un marqueur de départ sans
résultat associé exige un rapprochement avant toute décision. En cas
d'incident, l'export peut être partiel. Les rapports complets ne sont
produits qu'après la collecte. Rétention de l'archive de 30 jours.

163 tests ciblés réussis et actionlint 1.7.9. Répétition du transport
simulé sur les trois archives d'entrée, correction séparée des séries,
contrôles négatifs de duplication, altération, budget et interruption.
