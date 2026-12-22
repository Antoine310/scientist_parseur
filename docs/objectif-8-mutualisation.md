# O8-E · Mutualisation des réponses

## Contrat figé avant mesure

Rejouer les 12 questions Q6 sur CV32E40P et CVA6 RV64 dans les trois
modes D4 (intégral, 2048 et 8192 avant compléments). Garder toutes les
requêtes et réponses des sondages D4, y compris les refus. Vérifier leurs
empreintes, leurs coûts et l'ordre. Ne jamais mutualiser entre questions,
architectures ou budgets.

1. E1 · Dénombrer les occurrences de faits par instance et slot après
   expansion, distinguer répétition exacte et variantes. Intersecter chemins
   et réponses terminales, sans attribuer une équivalence fonctionnelle.
2. E2 · Mutualiser des sous-arbres JSON exactement répétés (seuil initial
   de 64 octets), sans enlever les chemins, alternatives ou métadonnées.
3. E3 · Lecteur indépendant et tests de corruption. Exiger une égalité
   octet par octet du JSON canonique reconstruit avec chaque réponse D4.
4. E4 · Comparer JSON, texte balisé, tables et hybride. Inclure dictionnaires
   et syntaxe, conserver les surcoûts et vérifier chaque décodage.
5. E5 · Ventiler les coûts cl100k_base par architecture et mode, contrôler
   les témoins sur les données reconstruites. Référence intégrale D4 de
   366200 tokens, 46 faits sur 46 et 12 questions complètes. Référence
   à 2048 avant compléments de 77081 tokens après extension, 43 faits et
   8 questions complètes. Conserver les cas négatifs F6, V3, V4, V5.

Les requêtes sont comptées sans modification. Un lot de réponses regroupées
est un contexte hors ligne, sans économie présumée sur les appels effectués
en direct. Ni mesure de compréhension LLM ni nouvelle qualification RTL.

Le contrat defd06a distingue ce panel des groupes fixes shared_context_v1.
Les réponses D4 comprennent aussi les enveloppes de budget et les lectures
terminales. Le regroupement historique et ses 17 tests restent inchangés.
Une collision locale de nom de fichier de test a fait baisser la collecte
lors du premier essai. Restauration intégrale avant publication et nouvelle
exécution avec les tests distincts. Aucune validation retenue du premier essai.

## #464 · O8-E1 — Inventorier les faits répétés dans les réponses D4

Base #463 a192de4c345354423649663267fb58fddaa61754. Sur 12 questions intégrales, 568 répétitions sur 830 occurrences, 80 faits distincts communs aux deux vues par somme intra-question. À 2048 et 8192 avant compléments, 53/175 et 150/358 répétitions. Aucune variante observée par site sur ce panel.

Validation locale, actionlint et pytest (4669 passed, 10 skipped in 15.33s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mutualiser uniquement les sous-arbres identiques.

## #465 · O8-E2 — Mutualiser les sous-arbres JSON exacts des réponses

Base #464 bf0d948a652585a672f85b0759e216bf26e51cb3. Sur 36 contextes, 943 entrées locales et 914204 octets contre 1760002 pour les listes initiales. Le gain en octets reste à confronter aux tokens. Le format réserve la clé $ref et refuse les flottants.

Validation locale, actionlint et pytest (4671 passed, 10 skipped in 14.80s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Reconstruire indépendamment chaque réponse et tester les corruptions.

## #466 · O8-E3 — Reconstruire les réponses avec un lecteur indépendant

Base #465 3175e3019ebd8b5e2fe9921c0999b78fdd2e4b23. 329 réponses dans 36 contextes identiques au JSON canonique D4. Les tests incluent un paquet écrit à la main, des références invalides et des changements de contenu et d’ordre. Entrées hors ligne de confiance, empreinte externe obligatoire.

Validation locale, actionlint et pytest (4672 passed, 10 skipped in 14.98s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer les formats et leurs coûts complets.

### Présentations E4

Chaque forme conserve la légende, les empreintes, les valeurs et l’ordre.
Le texte balisé utilise une ligne par champ de réponse avec valeurs JSON,
l’hybride une ligne par réponse, la table un schéma de colonnes par jeu de
clés, le JSON un objet unique. Les tables utilisent un indice de schéma
en tête de chaque ligne. Les structures imbriquées restent en JSON.
Aucune des formes ne mesure la charge cognitive de résolution des indices.

| Mode initial | D4 cumulé | JSON | Table | Texte | Hybride |
|---|---:|---:|---:|---:|---:|
| Intégral | 366200 | 148725 | 143744 | 158528 | 150868 |
| 2048 | 77081 | 57702 | 56654 | 60663 | 58475 |
| 8192 | 151500 | 101698 | 99626 | 106600 | 103199 |

## #467 · O8-E4 — Comparer quatre présentations réversibles hors ligne

Base #466 96a31e9488686e690acff49019d52f6f6859836f. 144 reconstructions exactes. En intégral, la table totalise 143744 tokens contre 148725 en JSON mutualisé et 366200 en cumul D4, requêtes incluses. Le texte balisé coûte 158528 tokens. Le coût de résolution par un modèle reste inconnu.

Validation locale, actionlint et pytest (4673 passed, 10 skipped in 16.13s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Ventiler les pertes, les gains et les refus par architecture.

### E5 · Coût et fidélité par architecture

| Architecture | Mode | D4 | Liste sans mutualisation | Table | Faits présents | Questions complètes | Hors plafond après extension |
|---|---|---:|---:|---:|---:|---:|---:|
| CV32E40P | Intégral | 252478 | 252403 | 72326 | 25/25 | 6/6 | sans plafond |
| CVA6 RV64 | Intégral | 113722 | 113673 | 71418 | 21/21 | 6/6 | sans plafond |
| CV32E40P | 2048 | 34717 | 34699 | 26456 | 24/25 | 5/6 | 6/6 |
| CVA6 RV64 | 2048 | 42364 | 42351 | 30198 | 19/21 | 3/6 | 6/6 |
| CV32E40P | 8192 | 69392 | 69366 | 45767 | 25/25 | 6/6 | 1/6 |
| CVA6 RV64 | 8192 | 82108 | 82068 | 53859 | 21/21 | 6/6 | 3/6 |

Les totaux incluent toutes les requêtes. En intégral, 5950 tokens de
requêtes et 137794 de contexte tabulaire. La liste brute groupée permet
d'isoler le petit effet de la concaténation. La table atteint le minimum
sur les 36 contextes. Les trois modes reprennent les mêmes questions et
ne constituent pas trois échantillons indépendants.

Contrôle des séquences avec l'oracle Q6 et des tokens RTL sur les réponses
reconstruites, mutualisé entre les formes sous égalité stricte des octets.
Les refus D4 restent inchangés. En particulier, V3 à 2048 conserve les
faits mais les deux séquences restent non liées. Les dépassements concernent
le total de la question après sondages. Les données ne comparent pas la
table au RTL brut et ne mesurent ni la génération, ni la latence, ni la
facturation API. Tester la lisibilité et la résolution de références sur
une réserve indépendante avant toute décision d'emploi par défaut.

Reproduction avec les entrées D4 dans le job cva6-compressed-decoder,
étape « Audit O8 shared context offline ». Le script check_shared_context
produit les cinq rapports de rtlprep-rq-o8-shared. Les clés encodent
architecture, question et mode (0 pour intégral).

## #468 · O8-E5 — Réconcilier coûts et fidélité sur les deux architectures

Base #467 e8ab8179c211693fa5a9a65da220441e716723de. La table atteint le coût minimum des quatre formats sur 36 contextes. 46/46 faits et 12/12 questions intégrales conservés. Après extension, dépassements dans 12/12 cas à 2048 et 4/12 à 8192. Les données portent sur le contexte assemblé, sans inférence.

Validation locale, actionlint et pytest (4674 passed, 10 skipped in 16.00s). CI et archives à vérifier sur le SHA publié. Voir le commentaire de certification de cette PR pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — O8-I et O8-F, coûts des index et préparation de la comparaison externe.
