# O8-H — Corpus et contrôle de séparation

H17 · [H11 à fichiers identiques](h17-cva6.md). Fort effet CSR. Séparer coût du format, fidélité et utilité des liens. Témoin à RTL constant avec index global, puis tâches traversant le récepteur. O9 reste conditionnel.

H16 · [Terra sur les tables](h16-cva6.md). 2/12 succès complets malgré 24,77 % de tokens économisés. Rapprocher les écritures manquantes du RTL avant toute conclusion sur le format.

H15 · [Tables réversibles](h15-cva6.md). 26,29 % de tokens d’entrée en moins face à A sur les trois fichiers. Mesurer les erreurs de lecture des tables et le coût complet avant routage.

H14 · [Contrôle sans filtre](h14-cva6.md). Surcoût JSON de 81,50 %. Isoler la sérialisation à faits constants avant toute décision de routage. Qualité LLM ouverte.

## Préenregistrement avant création du complément

Moteur et pilotes figés à #515, 7ebff32710c234023c9378ed1a28a1d74548ac3d.
Interdire l'ajustement du moteur, des représentations ou du choix des cas
sur les résultats de la réserve. Conserver intégralement la [strate 7E](rq3-reserved.md)
et ses oracles. Aucun ancien pilote, cas public ou variante de #415 admis.
Séparer les unités par famille. Rapporter les deux strates séparément.

- H1. Vérifier la disponibilité de 7E hors dépôt et figer les dénominateurs.
- H2. Contrôler une seconde strate hiérarchique privée, quatre familles
  distinctes et deux configurations par famille. Même source paramétrée
  par paire hors valeur de configuration. Lier chaque configuration à son
  oracle avant simulation. Exiger une différence fonctionnelle observée.
- H3. Constituer et vérifier les paquets. Publier exclusivement les reçus
  agrégés salés. Conserver les générateurs et le rejeu hors dépôt.
- H4. Noter trace exacte, valeur finale, abstention justifiée par deux
  états légaux, citations manquantes et surnuméraires, erreurs de format.
- H5. Vérifier un export isolé et un rejeu à blanc sans accès du candidat
  aux corrigés. Contrôler les dénominateurs et l'absence de fuite.

Les deux strates ont chacune 8 configurations de 4 questions. Deux
transitions simples distinctes, une séquence de deux fronts et une
indétermination nécessitant des témoins. Pour H2 imposer le recouvrement
des commandes dans un cas simple, un contraste avec une commande modifiée
et des stimuli identiques entre configurations. La difficulté croissante
est une hypothèse. Comparer les tables exhaustives de 1024 transitions
binaires par configuration à deux simulateurs, sans changer l'oracle
pour faire passer un échec. Contrôler les doublons de sources et tables.
Les transitions ne constituent pas des observations LLM indépendantes.

Cette réserve n'épuise pas les six niveaux de la feuille de route. Les cas
pipeline, mémoire, diagnostic CPU et modifications restent ouverts. Avant
appel, figer bras, versions des modèles, ordre, répétitions, critères,
budget par essai et cumulé, reprises et défaillances. Préserver les coûts
de construction, les résultats nuls et négatifs, la réserve et les dettes
A–K. Aucun appel de modèle ni sélection de stratégie RQ4 dans ce lot.

## #516 · O8-H1 — Figer le plan des deux strates expérimentales

Base #515 7ebff32710c234023c9378ed1a28a1d74548ac3d. Réserve 7E vérifiée hors dépôt sur son reçu original. Plan prospectif de 12 familles, 16 configurations et 64 questions. Le complément reste à constituer. La CI ne reçoit que les dénominateurs publics.

Validation locale, actionlint et pytest (4774 passed, 10 skipped in 17.72s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Contrôler les paires et les contrastes indépendamment des moteurs.

## #517 · O8-H2 — Vérifier les paires et refuser les collisions entre strates

Base #516 4755872f1d7d5ed2d037b72e47a0db90c6c4b8ec. Six mutations synthétiques rejetées. Les huit tables historiques sont distinctes. Contrôle de la paire de paramètres, des stimuli et des populations sans accès CI aux questions privées.

Validation locale, actionlint et pytest (4775 passed, 10 skipped in 18.88s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Sceller les nouveaux cas et vérifier les tables sur deux simulateurs.

## Provenance et séparation

Le reçu H engage 31 fichiers externes selon le cadrage de manifeste 7E,
dont un nonce privé de 32 octets. Vérifier les deux répertoires par
`python -m scripts.h_receipt --private "$LEGACY" "$EXTENSION"`.
Le vérificateur ne lance aucun programme de ces répertoires. Le contrôle
public seul ne démontre ni la disponibilité des paquets ni une simulation.
Les reçus ne permettent pas de reconstruire les fichiers privés.

La strate H comprend quatre paires de circuits hiérarchiques synthétiques.
Les oracles arithmétiques sont distincts du RTL et du moteur. Les questions,
réponses et sources ont été figées avant simulation, puis comparées à leurs
empreintes après exécution. Icarus et Verilator partagent le banc de test.
La réserve historique a été vérifiée sur les résultats archivés sans nouvelle
simulation. Les 16 tables et les 64 identifiants sont distincts. Aucune
identité exacte de fichier RTL avec les répertoires benchmarks et examples.
Ce test de doublons ne détecte pas les variantes sémantiques.

Le même assistant a conçu la strate H et son oracle. Le gel du moteur
précède ces cas, mais cette séparation ne garantit pas une conception
indépendante par un tiers, ni l'absence de contamination du modèle auteur.
Exclure cette conversation des évaluations et distinguer les strates
lorsqu'un modèle auteur participe. Aucune question privée ne doit servir
à mettre au point le moteur ou à sélectionner une représentation gagnante.

## #518 · O8-H3 — Sceller le complément hiérarchique après double simulation

Base #517 bebba9ec6ac9d7a6ce02b960907061c63000a7cb. 8 192 transitions supplémentaires concordent avec les tables figées sous Icarus et Verilator 5.040. Vérification privée des deux paquets et des 16 tables distinctes. La CI publique contrôle le reçu, sans accès aux simulations privées. Même auteur pour le complément et ses oracles.

Validation locale, actionlint et pytest (4776 passed, 10 skipped in 18.77s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Tester la notation sur des témoins publics fictifs.

## Barème par réponse

Trois champs JSON stricts, trace, witnesses et support. Pour une réponse
déterminée, fournir une valeur entière après chaque front et une liste
vide de témoins. Pour une abstention, trace nulle et deux états initiaux
légaux donnant deux résultats finaux différents. Une abstention sans
témoins reste enregistrée, sans crédit de justification. Évaluer les
témoins dans la table indépendante sans imposer ceux du corrigé.

Rapporter séparément valeur terminale et trace sur les cas déterminés,
abstention justifiée sur les cas indéterminés, lignes manquantes et en
excès, échecs de format et réponses absentes. Le score strict exige la
trace complète ou l'abstention justifiée, et exactement le support de
référence. L'ordre des lignes est libre. Les doublons sont invalides.
Les citations alternatives légitimes peuvent être pénalisées. Le score
ne mesure pas la qualité d'une explication libre. Conserver les échecs
dans le dénominateur, agréger par famille puis par strate.

## #519 · O8-H4 — Noter les traces et les abstentions avec témoins alternatifs

Base #518 c81b768479dacad148e74abf17c41ecba90dfee1. Contrôles publics sur témoins distincts, citations, ordre des valeurs et erreurs de format. Les sorties absentes restent séparées des réponses invalides. Aucun score modèle.

Validation locale, actionlint et pytest (4778 passed, 10 skipped in 20.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Auditer hors ligne la préparation de messages isolés.

## Essai à blanc H5

Sur l'hôte privé de l'évaluateur, exécuter
`python -m scripts.h_isolation "$LEGACY" "$EXTENSION" --dry-run`.
Le contrôle local a construit 64 messages RTL brut distincts et vérifié
64 corrigés, 64 absences et 64 réponses invalides. Ces autocontrôles
vérifient la plomberie du barème, sans mesurer la performance d'un modèle.
Une copie de sauvegarde H restaurée hors dépôt passe le même contrôle.

Pour une émission unique, remplacer le dernier argument par
`--emit H 0` ou `--emit 7E 0`, indice privé de 0 à 31. Envoyer seulement
les octets résultants dans une session neuve, sans outil, historique,
système de fichiers, autres cas ou retour de score. La commande
`--grade H 0` lit une réponse sur son entrée standard, après clôture de la
session. La correspondance privée des indices avec les cas suit l'ordre
des répertoires triés puis l'ordre des questions, sans constituer un ordre
d'exécution. Ne jamais exposer cet outil ou le paquet à un candidat.

La séparation des données et des commandes ne garantit pas l'isolation
du service distant. Les deux strates diffèrent aussi par leurs consignes
d'origine. Aucun envoi à un fournisseur. La CI teste seulement le schéma
et des données fictives. Les paquets privés doivent être conservés séparément
du dépôt et des journaux publics. Aucun stockage externe durable vérifié.
Les bras ciblés et RTLPrep restent à qualifier à l'aveugle, avec les mêmes
stimuli et contraintes de citation. Les modèles, l'ordre équilibré, le coût
et les plafonds devront être figés avant le premier essai réel.

## #520 · O8-H5 — Isoler les messages et rejouer le barème à blanc

Base #519 19576dd91b1b196b01e478711520d57a7f87d8b3. 64 messages RTL brut distincts, 64 corrigés reconnus et 128 contrôles de réponses absentes ou invalides. Rejeu local après restauration de la sauvegarde privée H. Aucun score modèle. Aucun cas privé dans les archives Actions.

Validation locale, actionlint et pytest (4779 passed, 10 skipped in 19.01s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Geler les bras, les coûts, les modèles et les conditions d’isolation avant toute inférence.

## H6–H8 — Préenregistrement des conditions hors ligne

Base #520, 2c4166ec02c957af9fd168ca71082b8dd6f8d2ed. Conserver les deux
paquets et le moteur gelés. Les contrôles publics sont synthétiques. Ne pas
ajuster les formats ou les questions selon les réponses ou les coûts privés.

- #521. Garder R0 identique à H5. R1 sélectionne les lignes porteuses de
  lexèmes du fichier unique, sans connaissance des réponses. I ajoute un
  index syntaxique de modules et de sites d'écriture. R2, R3, R4 et R9
  réutilisent respectivement les encodeurs JSON, colonnes, table et hybride
  avec une projection commune des lignes, affectations syntaxiques et
  instances actives. Vérifier la réversibilité et la présence des citations
  après construction. Signaler les incompatibilités sans substitution.
- #522. Mesurer séparément la construction par configuration et le rendu
  par question. Compter les messages entiers avec cl100k_base à 2048 et
  8192 tokens. Chiffrer des hypothèses explicites, sans autoriser de dépense.
- #523. Rejouer le plan hors ligne, isoler les émissions, mesurer les
  doublons, alterner les conditions et tester les refus budgétaires.
  Conserver les résultats manquants et les erreurs. Aucun appel réseau.

L'unité d'analyse est la famille. Les deux configurations de H restent
appariées. Les sept conditions n'impliquent pas sept contenus distincts.
Conserver R1 même si le ciblage se réduit à R0. Aucun gain de modèle
déduit du volume livré. Les variantes par blocs, MCP et les diagnostics
CPU restent à étudier en dehors de ce protocole monofichier.

## #521 · O8-H6 — Préparer sept conditions sur la réserve sans exposer les corrigés

Base #520 2c4166ec02c957af9fd168ca71082b8dd6f8d2ed. 448 messages hors ligne sur 64 questions. Aucun refus de construction ni ligne de support manquante. Les quatre vues structurées conservent les lignes et les mêmes métadonnées. Présence des citations requises, sans validation de la réponse du modèle.

Validation locale, actionlint et pytest (4782 passed, 10 skipped in 20.67s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Mesurer construction, rendu et tokens. Chiffrer les scénarios sans appel.

## Mesure H7 sur la réserve gelée

Un passage local, une construction par configuration et par condition,
quatre consultations par construction. Durées en millisecondes cumulées
sur cette machine, sans lecture des paquets, notation, comptage ni réseau.
La construction inclut le contrôle de réversibilité pour R2–R4 et R9.
Les temps courts ne constituent pas une comparaison de performance robuste.

| Condition | Entrée cl100k_base | Construction | Rendu |
|---|---:|---:|---:|
| R0 | 29 016 | 0,13 | 2,42 |
| R1 | 29 016 | 39,50 | 2,29 |
| I | 34 768 | 5,06 | 2,63 |
| R2 | 63 096 | 12,22 | 2,95 |
| R3 | 51 548 | 14,34 | 2,65 |
| R4 | 55 456 | 16,49 | 2,61 |
| R9 | 64 628 | 12,01 | 2,66 |

Les 64 messages R1 sont identiques octet pour octet à R0. Conserver cette
égalité et mutualiser les appels au sein d'une même question et répétition.
Ne pas compter les alias comme observations indépendantes. Les 448 messages
entrent sous 2048 tokens avant enveloppe. 384 contenus distincts par modèle
et répétition, 298 512 tokens, dont 137 696 en 7E et 160 816 en H.
Ce surcoût des vues enrichies concerne ces petites sources monofichier.

Scénarios en USD hors taxes. Reprise des tarifs historiques du 16 décembre
2026 dans scripts/rq3_standard.py, entrée non cachée et sortie par million
respectivement 1 et 5 pour Terra, 2 et 10 pour Sol. Ajouter 64 tokens
d'enveloppe hypothétiques par requête aux mesures hors ligne, soit 323 088
en entrée. Hypothèses de sortie totale facturable incluant le raisonnement
éventuel, sans addition supplémentaire. Un seul passage, aucun nouvel essai.

| Sortie par appel | Terra | Sol | Ensemble |
|---|---:|---:|---:|
| 512 | 1,306128 | 2,612256 | 3,918384 |
| 2048 | 4,255248 | 8,510496 | 12,765744 |

Ces scénarios ne sont ni des plafonds garantis ni des devis actuels.
Aucune estimation fiable de la longueur réelle des réponses. Revalider
les modèles, prix, comptage fournisseur, change, frais et autorisations
avant lancement. La dépense réelle du lot est nulle.

## #522 · O8-H7 — Mesurer les coûts des conditions et isoler les doublons

Base #521 662613c6cd9f4d75a342a9eb3d16b10008d0c3e5. 64 égalités R1 et R0 à question identique. 384 contenus distincts, 298 512 tokens avant enveloppe. 3,918384 USD hypothétiques pour un passage Sol et Terra à 512 tokens de sortie, tarifs historiques sans taxes. Aucun devis fournisseur.

Validation locale, actionlint et pytest (4784 passed, 10 skipped in 18.13s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Répéter hors ligne les émissions, la notation et les refus de plafond.

## H8 — Répétition hors ligne et reprise

Depuis l'hôte privé et son environnement épinglé, employer
`python -m scripts.h_rehearsal --private "$LEGACY" "$EXTENSION" "$RANKS"`
avec l'archive js-tiktoken historique. Pour les agrégats temporels, remplacer
h_rehearsal par h_cost. Le rendu individuel hors ligne est disponible avec
`python -m scripts.h_matrix "$LEGACY" "$EXTENSION" --emit H R4 0`.
Ne jamais joindre les paquets, les reçus de notation ou l'outil au candidat.

Les 384 messages, une fois chacun, ont été vérifiés avant émission puis
reconstruits à empreinte identique et transmis à des processus locaux neufs
avec environnement hérité vide, répertoire temporaire, Python isolé et
entrée standard. Le destinataire de confiance vérifie la forme et renvoie
une empreinte, sans réponse de modèle. Ce test n'établit pas le confinement
système contre du code hostile ni l'isolation d'un fournisseur. Chaque
condition distincte occupe chaque position 10 ou 11 fois sur les 64 cas.
L'ordre cyclique ne garantit pas l'équilibre des effets de succession.

Le maximum observé est de 1241 tokens avec la marge théorique de 64.
Contrôle prospectif par appel de 2048 tokens en entrée et 512 en sortie,
puis plafonds de simulation par modèle et commun de 4 USD sur la somme
des réservations estimées. Refus synthétiques séparés des dépassements
d'entrée, par essai et cumulés. Aucun paiement, aucune autorisation de
lancement. Le plafond de répétition est fictif et ne doit pas servir de
garantie de facturation. Si chaque entrée atteignait 2048, le plafond
théorique agrégé des deux modèles à ces tarifs serait de 5,308416 USD.

Avant exécution réelle, sélectionner les modèles disponibles et tarifs,
vérifier le compte exact par fournisseur, valider le nombre de répétitions,
les limites de sortie et le budget, brancher le registre de réservation
persistant et les blocages de reprise. Aucun contrôle privé ne dépend du
succès de la CI fictive. Préserver les deux réserves hors dépôt.

## #523 · O8-H8 — Répéter le plan isolé et tester les refus budgétaires

Base #522 d65de9eb35bdff210f4c1af86bce1e56649803d2. 384 messages reçus par des processus locaux distincts. Maximum 1 241 tokens avec marge conventionnelle. Trois dépassements synthétiques refusés. Le plafond commun de 4 USD est fictif, sans autorisation ni garantie de prix. Aucun résultat de modèle.

Validation locale, actionlint et pytest (4785 passed, 10 skipped in 22.94s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier disponibilité, tarifs, comptage fournisseur, registre de dépense et autorisation avant lancement.

## H9 — Vérification opérationnelle du 18 décembre 2026

Le [contrôle GitHub](https://github.com/Antoine310/scientist_parseur/actions/runs/50333393055)
sur main 0b4ecc218c027f25f62e21e1697e2b7936d26374 confirme la présence du
secret de l'ancien pilote public. La collecte est ignorée en mode check.
Ce résultat ne confirme ni crédit, ni validité de clé, ni accès aux modèles.
Le moteur H et les paquets privés sont séparés de cet environnement.
Aucun transfert de clé ou de corpus par les journaux ou les branches.

Vérification des [tarifs standard courts](https://developers.openai.com/api/docs/pricing/)
et du [taux BCE](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml).
Au 18 décembre, USD par million de tokens en entrée non cachée et en sortie
respectivement 1 et 5 pour gpt-6.1-terra, 2 et 10 pour gpt-6.2-sol. Le taux
de référence est de 1,0704 USD par euro. L'ajout conventionnel de 20 %
est une hypothèse de calcul, sans accès aux taxes ou frais du compte.

Le transport fictif de scripts.h_preflight réutilise le codec standard et
le journal SQLite. Le contrôle local avec les arguments
`--private "$LEGACY" "$EXTENSION" "$RANKS"` simule une réservation par
message, une pause après le premier, une reprise et une relecture complète
pour chaque modèle. Les journaux de test sont temporaires. Les 768 réponses
synthétiques simulent volontairement une sortie incomplète à la limite de
512 tokens. Aucun résultat expérimental sur la capacité des modèles.

Pour H9, restreindre le maximum d'entrée par essai à 1408 au lieu des 2048
de la répétition H8, avec rejet au-delà. Les longueurs locales restent des
approximations. Le maximum théorique pour 384 essais devient 1,523712 USD
pour Terra et 3,047424 USD pour Sol. Les seuils de simulation respectifs
de 1,76 et 3,10 USD s'appliquent séparément. Les 4,571136 USD correspondent
à environ 5,13 EUR arrondis par excès avec la provision. Les phases de
sonde, reprises et répétitions sont exclues de ce calcul.

Avant appel réel, exiger un environnement privé doté de l'accès fournisseur,
un contrôle du comptage réel, des reçus persistants, un verrou contre les
doubles lancements et un arrêt sur transport incertain. Aucun démarrage
d'inférence depuis H9. Les plafonds simulés ne sont pas des plafonds bancaires.

## #524 · O8-H9 — Tester le registre et les plafonds avec un transport fictif

Base #523 783983dcff31e0dad3fd49dcad36b57f87566688. 768 requêtes simulées sur les deux réserves. Arrêt et reprise des registres, refus des entrées hors plafond et des réservations incertaines. Aucun appel de modèle. Contrôle public de présence de clé réussi sur GitHub, accès local indisponible.

Validation locale, actionlint et pytest (4789 passed, 10 skipped in 22.84s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Valider le comptage et les modèles depuis un environnement privé avant toute génération.

## H10 · Mesure appariée du 18 décembre 2026

Autorisation de la campagne privée avec plafond de 6,50 EUR. Base #524
77cc9455313665c60ba4b6e3babe89519a43973e. Les mentions d'absence
d'inférence H1–H9 décrivent les étapes antérieures. Les deux réserves sont
désormais utilisées. Conserver les cas et les réponses hors dépôt.

Deux sondes hors corpus puis 64 questions par modèle, un seul passage par
contenu distinct. R1 est identique à R0 et partage sa mesure. Aucun septième
échantillon. I ajoute un index, R2 est le JSON, R3 les colonnes, R4 la
table et R9 l'hybride. Ordre cyclique H8 de soumission prévue, deux modèles
entrelacés, quatre travailleurs sur les douze premiers essais inclus,
puis dix. L'ordre effectif peut varier. Aucun choix selon le score.

API Responses standard via le proxy HTTPS Cloud, sans redirection ni
relance automatique, profil Standard de rq3_standard avec effort medium,
store=false, aucune conversation ni outil. Comptage fournisseur avant
génération, plafonds 1408 et 512 incluant le raisonnement. Verrou local,
un journal SQLite par modèle et position. Une réservation incertaine
bloque la reprise. La première connexion directe au comptage était
inaccessible, avant génération. Les sondes et la collecte ont utilisé
le proxy. Aucun accès aux corrigés dans les requêtes. Le service distant
reste hors contrôle de l'évaluateur.

Rejeu en lecture seule depuis le dépôt avec l'environnement épinglé
`python -m scripts.h_results "$LEGACY" "$EXTENSION" "$LEDGERS"`.
Le chemin privé contient les sous-répertoires MODEL-INDEX, indice à
partir de zéro dans h_preflight.schedule. Empreinte SHA-256 des empreintes
binaires des registres, ordre BUDGET puis position, sondes exclues.

0e86345b8e39ababdad9c6c25f36ea4079d002147c36cbbbd564ef6d4743aac7

Lecture par strate, 32 questions dont 24 déterminées et 8 indéterminées.
Fin et trace sur 24, témoins justifiant l'abstention sur 8. Strict sur 32
exige aussi les citations exactes. Lignes manquantes et en trop cumulées
sur les réponses valides. Gains et pertes stricts appariés face à R0.
Familles en progrès et en recul selon le solde de leurs scores, égalités
omises. H associe deux configurations par famille (4 familles), 7E une
seule (8 familles). Les familles ont le même poids au sein de chaque strate.

### gpt-6.1-terra

| Strate | Vue | Fin | Trace | Témoins | Strict | Lignes −/+ | Invalides | Absentes | Gains/pertes | Familles +/− |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7E | R0 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | I | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R2 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R3 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R4 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R9 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R0 | 24 | 24 | 0 | 22 | 0/2 | 8 | 0 | 0/0 | 0/0 |
| H | I | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 2/0 | 2/0 |
| H | R2 | 24 | 24 | 0 | 23 | 0/1 | 8 | 0 | 2/1 | 2/1 |
| H | R3 | 24 | 24 | 0 | 22 | 3/4 | 8 | 0 | 2/2 | 2/2 |
| H | R4 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 2/0 | 2/0 |
| H | R9 | 24 | 24 | 0 | 9 | 12/22 | 8 | 0 | 0/13 | 0/4 |

Coûts et volumes sur 64 questions. Le taux macro strict pondère chacune
des 12 familles à égalité. La durée moyenne inclut le réseau et exclut
le comptage et la construction du contexte.

| Vue | Strict /64 | Macro % | Entrée | Sortie | Total | USD | Moyenne s |
|---|---:|---:|---:|---:|---:|---:|---:|
| R0 | 46 | 72.92 | 28248 | 6556 | 34804 | 0.061028 | 2.97 |
| I | 48 | 75.00 | 34000 | 5468 | 39468 | 0.061340 | 2.50 |
| R2 | 47 | 73.96 | 62352 | 5289 | 67641 | 0.088797 | 3.73 |
| R3 | 46 | 72.92 | 50716 | 7135 | 57851 | 0.086391 | 4.50 |
| R4 | 48 | 75.00 | 54528 | 4925 | 59453 | 0.079153 | 2.81 |
| R9 | 33 | 59.38 | 63948 | 7411 | 71359 | 0.101003 | 3.27 |

### gpt-6.2-sol

| Strate | Vue | Fin | Trace | Témoins | Strict | Lignes −/+ | Invalides | Absentes | Gains/pertes | Familles +/− |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7E | R0 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | I | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R2 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R3 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R4 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| 7E | R9 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R0 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | I | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R2 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R3 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R4 | 24 | 24 | 0 | 24 | 0/0 | 8 | 0 | 0/0 | 0/0 |
| H | R9 | 24 | 24 | 0 | 23 | 0/1 | 8 | 0 | 0/1 | 0/1 |

Coûts et volumes sur 64 questions. Le taux macro strict pondère chacune
des 12 familles à égalité. La durée moyenne inclut le réseau et exclut
le comptage et la construction du contexte.

| Vue | Strict /64 | Macro % | Entrée | Sortie | Total | USD | Moyenne s |
|---|---:|---:|---:|---:|---:|---:|---:|
| R0 | 48 | 75.00 | 28248 | 2125 | 30373 | 0.077746 | 1.31 |
| I | 48 | 75.00 | 34000 | 2139 | 36139 | 0.089390 | 1.23 |
| R2 | 48 | 75.00 | 62352 | 2019 | 64371 | 0.144894 | 1.34 |
| R3 | 48 | 75.00 | 50716 | 2202 | 52918 | 0.123452 | 1.21 |
| R4 | 48 | 75.00 | 54528 | 2074 | 56602 | 0.129796 | 1.20 |
| R9 | 47 | 73.96 | 63948 | 2121 | 66069 | 0.149106 | 1.20 |

### Interprétation et limites

Les 768 générations sont complètes, sans refus, troncature ni cache
facturé observé. Les 576 traces déterminées sont exactes. Les différences
strictes sur ces questions proviennent des citations. Sur H, Terra gagne
deux questions avec I ou R4 face à R0. R9 en perd treize. Sur Sol,
aucune vue ne bat R0. Toutes les vues enrichies coûtent davantage au
total sur ce corpus monofichier. La diminution des sorties de Terra
avec I ne suffit pas à compenser les entrées au tarif standard.

Les 192 réponses indéterminées utilisent toutes `[null]` au lieu du
`null` attendu. Zéro abstention conforme. Diagnostic exploratoire après
observation, sans réécriture, sans modifier la note ni créditer les
citations invalides. Nombre de paires de témoins menant réellement à
deux états finaux distincts dans la table indépendante, sur 16 par vue.

| Modèle | R0 | I | R2 | R3 | R4 | R9 |
|---|---:|---:|---:|---:|---:|---:|
| Terra | 10 | 10 | 14 | 12 | 11 | 15 |
| Sol | 16 | 16 | 16 | 16 | 16 | 16 |

La formulation autorise une lecture par front plausible. Ne pas attribuer
tous les échecs au raisonnement matériel. Ne pas changer le barème historique.
Tester un schéma explicite sur de nouvelles familles avant toute conclusion.
Effet plafond, un passage, petit nombre de familles, consignes différentes
selon la strate, provenance commune de H et du correcteur. Aucun transfert
démontré au CPU, aux grands contextes, au ciblage distinct ou aux agents MCP.

Tarifs et change H9 revérifiés le 18 décembre. Mesure des usages par
l'API hors construction locale, sans créditer de remise. Terra 0,477712 USD,
Sol 0,714384 USD, sondes 0,000111 USD. Total 1,192207 USD, environ
1,34 EUR avec la provision H9. Facturation et solde non consultés.
Aucune répétition supplémentaire. Relecture indépendante du code de
notation par un second calcul local sur les 770 reçus, unicité des réponses,
comptages et tarifs, traces recalculées depuis les tables, témoins, notes
strictes et ventilations par strate. Même opérateur et mêmes oracles.
Les archives CI publiques ne contiennent ni n'authentifient ces reçus.
