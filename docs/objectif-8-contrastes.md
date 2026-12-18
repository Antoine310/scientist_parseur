# O8-G10–G12 — Préparer cinq conditions appariées

Préenregistrement avant les mesures. Les formats sont des variables de test.
Aucune extension de l'interface publique ni choix de format par défaut.

1. #494 croiser 2, 8, 32 et 128 ports par instance avec deux niveaux de
   répétition des noms de signaux. Garder les mêmes longueurs et contrôler
   le nombre de tokens des noms isolés. Rejouer R2, R3 et R4 sans modifier
   leurs encodeurs. Microbanc synthétique de sérialisation uniquement.
2. #495 construire des consultations sur le banc F9 à deux configurations
   avec oracles manuels séparés. R0 contient tous les fichiers, R1 les
   fichiers trouvés par noms d'instances, R2/R3/R4 tous les ports des
   instances demandées. Mesurer le message complet, explications de format
   comprises. Vérifier les réponses attendues sur les trois décodages.
3. #496 transférer sur les deux CPU, vérifier les ancres physiques et
   préparer la notation hors ligne. Distinguer réponse correcte, erreur,
   citation incorrecte, abstention et réponse invalide.

Une observation par question et condition. Aucun oracle, score ou reçu dans
le message. Compter hors ligne avec cl100k_base sans enveloppe fournisseur.
À information égale comparer les trois projections. Les sources restent des
témoins distincts, y compris si le filtrage lexical manque des informations.
À budget égal tester l'admissibilité de messages entiers à 2 048 et 8 192
tokens, sans couper les sources ni déclarer un échec du modèle. Consigner
chaque dépassement. Ni génération ni estimation de qualité par la taille.

Les corpus publics de développement ne remplacent pas la réserve H.
Avant inférence, prévoir questions indépendantes, ordre équilibré, appels
isolés, modèle et limites identiques, coût de construction et de recherche,
latence, tokens entrée, raisonnement si disponible, sortie et total sans
double compte. Conserver les résultats négatifs. Maintenir les dettes A–K,
la comparaison causale et temporelle, les questions de sécurité et RQ4.

## #494 · O8-G10 — Isoler taille et répétition des signaux à schéma constant

Base #493 17c162b61be4b55258c55035600b8fad0938fee1. Huit cellules synthétiques et 24 décodages. À deux ports R4 coûte 85 tokens contre 118 à 121 pour R3. À huit ports R3 coûte 244 à 265 contre 277 pour R4. Aucun seuil universel déduit.

Validation locale, actionlint et pytest (4727 passed, 10 skipped in 17.28s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Préparer les questions appariées et les messages complets.

## #495 · O8-G11 — Apparier les cinq messages sur deux configurations du banc

Base #494 3960b8c8ecd0da3f49ba45d80d964ea7604ab6ad. Quatre questions déclinées sur deux profils, 40 messages complets sous 2 048 tokens. R1 est le plus court dans les huit cas. Les 24 décodages dérivés concordent avec les réponses manuelles. Les questions ne sont pas indépendantes entre profils.

Validation locale, actionlint et pytest (4729 passed, 10 skipped in 17.87s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Transférer sur CPU et tester le barème sans modèle.
