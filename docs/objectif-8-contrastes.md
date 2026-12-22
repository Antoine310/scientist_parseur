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

## Pilote public hors ligne

Les 8 consultations du banc (4 questions répétées sur 2 profils) et les
6 questions CPU portent uniquement sur les connexions directes. Les
questions partagent des sites. Aucun test de généralisation statistique.
Les extraits manuels sont dans scripts/port_answers.py, à garder hors du
contexte du candidat. Les noms d'instances sont fournis à toutes les
conditions. R1 sélectionne par dernier identifiant entier, commentaires
inclus, sans consulter les oracles. R0 et R1 incluent les numéros de ligne.
R2 à R4 ont accès à l'élaboration et au chemin exact. Les questions ne
demandent pas de retrouver la configuration active. La présence du fichier
ne garantit ni la résolution des macros ni la complétude du contexte.

| Tokens du message | R0 | R1 | R2 | R3 | R4 |
|---|---:|---:|---:|---:|---:|
| CV32E40P LSU | 205965 | 16417 | 3549 | 2681 | 2924 |
| CV32E40P ID/EX | 205979 | 19986 | 25802 | 18032 | 21257 |
| CV32E40P mixte | 205997 | 16449 | 9399 | 6728 | 7655 |
| CVA6 arrêt | 1148553 | 27620 | 3836 | 3027 | 2978 |
| CVA6 contrôleur et commit | 1148562 | 27629 | 6650 | 5028 | 5091 |
| CVA6 flush | 1148582 | 35391 | 19919 | 14676 | 15087 |
| Admissibles à 8192 sur 6 | 0 | 0 | 3 | 4 | 4 |

Aucun message CPU à 2048. Ne pas lancer un essai à cinq conditions sur
ces budgets en éliminant les dépassements. R1 est plus court que R2 et R4
sur ID/EX. Prochain contrôle avant inférence, ajouter séparément une
sélection RTL par blocs syntaxiques sans accès aux réponses, conserver R1
et prévoir des questions communes admissibles. Les 40 messages du banc
passent à 2048. R1 y est toujours le plus court. Les tokens de sortie,
les erreurs réelles des modèles et les coûts financiers restent inconnus.

### Reproduction

Reprendre le bloc Compare experimental port representations du workflow
cva6-compressed-decoder. Les reçus factor.json, paired.json et cpu.json sont
dans rtlprep-rq-o8-views. À partir des mêmes sources et rapports, émettre
un seul message puis noter séparément une réponse enregistrée localement.

```sh
python -m scripts.paired_cpu reports upstream_cv32e40p_hierarchy upstream_cva6_core --emit cva6-rv64 mixed R3 > message.txt
python -m scripts.score_ports cva6-rv64 mixed < reponse.json
```

Vérifier le SHA-256 du message sans ajouter de saut de ligne. N'envoyer
que ses octets dans une session isolée. Le barème strict par cible exige
l'expression locale, le fichier et la ligne. Une longueur de liste erronée
invalide toute la réponse. Une expression fausse prime sur la citation.
Aucune assimilation d'une abstention à une erreur de syntaxe.

## #496 · O8-G12 — Préparer les six consultations CPU et leur notation isolée

Base #495 6cda7b9bffea686072b3ee06d172ef9b0fd23b9e. 30 messages sur les deux CPU, 13 ancres manuelles, 18 restitutions des vues dérivées. Aucun message CPU admissible à 2 048 tokens. À 8 192, R2 en admet trois, R3 et R4 quatre chacun, R0 et R1 aucun. Notation testée sur réponses synthétiques uniquement.

Validation locale, actionlint et pytest (4740 passed, 10 skipped in 17.41s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Conserver R1 et comparer séparément des extraits RTL par blocs avant tout essai à budget égal.
