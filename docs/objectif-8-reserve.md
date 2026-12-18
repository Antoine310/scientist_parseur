# O8-H — Corpus et contrôle de séparation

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
