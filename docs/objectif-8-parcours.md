# O8-G16–G21 — Granularité et parcours entre fichiers

Protocole avant mesure. Conserver les résultats négatifs et dénominateurs
des #485–499. Ne pas décider du routage ni consommer la réserve H.

- #500 filtrer R2, R3 et R4 sur les couples publics chemin et port exacts.
  Réutiliser les 14 consultations et leur barème. Conserver les refus.
- #501 filtrer le RTL par connexions nommées dans les blocs candidats,
  indépendamment du moteur. Garder les lignes entières et les homonymes.
  Comparer la granularité demandée, sans présumer une information identique.
- #502 figer des parcours CPU entre fichiers à partir de la seule extrémité
  profonde, avec restitution des raccordements successifs dans les parents.
- #503 tester renommages, collisions de noms et cas non résolus. Distinguer
  les candidats syntaxiques de la résolution dans une configuration.
- #504 contrôler les citations, la fidélité des décodages et les coûts. Ne
  fournir aucun port intermédiaire attendu à la recherche. Garder séparés
  les cas de lecture directe et de reconstruction.
- #505 préparer les messages isolés et la notation hors ligne avant LLM.

Mesurer les messages entiers avec cl100k_base à 2048 et 8192 tokens et
sans plafond. Les formats dérivés bénéficient de l'élaboration. Distinguer
le prix du contexte de celui de la recherche et de la construction, des
sorties et du raisonnement. Un chemin de ports ne prouve ni influence ni
temporalité. Aucun appel payant. Maintenir les dettes A–K et RQ4.

## #500 · O8-G16 — Restreindre les vues aux ports demandés sans perdre les refus

Base #499 9dda6f3cefb70cecb85bf9c01ab8d24f48987b8d. 42 messages sur 14 consultations. Les six entrées CPU totalisent 2 493 tokens en R2, 2 799 en R3 et 2 337 en R4. Les couples sont fournis, aucune recherche de chemin implicite.

Validation locale, actionlint et pytest (4756 passed, 10 skipped in 21.30s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer au RTL filtré sur les mêmes noms.

## #501 · O8-G17 — Comparer les lignes RTL et les vues sur les seuls ports nommés

Base #500 83e2eb9573af96e4b29eaf2cacefb61871f32494. Les 29 cibles ont une ligne dans la sélection R1c. Sur CPU les messages totalisent 919 tokens en R1c contre 2 337 en R4. Les lignes adjacentes et les attributs de type diffèrent. Aucune conclusion sur la qualité des réponses.

Validation locale, actionlint et pytest (4757 passed, 10 skipped in 18.94s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Passer de la lecture directe à la remontée entre fichiers.

## #502 · O8-G18 — Remonter les ports entre fichiers par identité de symbole

Base #501 270b812875c3c209a783988936d9018537b5c644. Six parcours publics de deux ou trois niveaux, 15 raccordements avec répétitions. Chaque jonction vérifie le symbole élaboré ainsi que le nom. Oracles transcrits sur le RTL après exploration des reçus, sans indépendance de sélection. Aucune preuve fonctionnelle.

Validation locale, actionlint et pytest (4758 passed, 10 skipped in 22.05s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Éprouver les collisions et les ruptures de continuité.

## #503 · O8-G19 — Tester les renommages et les collisions de noms

Base #502 c11ab8eb181aeeaf05348f8c0202a251e94a1529. 36 contrôles sur des copies de six parcours et six paires de blocs synthétiques homonymes. Renommages cohérents conservés, doublons et ruptures de symbole arrêtés. Ces contrôles ne sont pas de nouvelles observations CPU.

Validation locale, actionlint et pytest (4759 passed, 10 skipped in 19.50s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer les coûts des parcours sans nom intermédiaire fourni.

## #504 · O8-G20 — Comparer dix conditions sur les parcours entre fichiers

Base #503 9d22755a577d8f1080c363607536f117c83def45. 60 messages. R1b contient les 15 lignes attendues. R1c restitue les sites sur cinq parcours, puis bloque sur la portée generate de la FPU. Ses 130 tokens incomplets sont exclus des comparaisons à couverture constante. Les projections par port utilisent les symboles élaborés.

Validation locale, actionlint et pytest (4760 passed, 10 skipped in 18.99s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Préparer les appels isolés et le barème hors ligne.

## Bilan pilote public

Sur les six lectures directes CPU de #496, les entrées totalisent 919 tokens
pour le RTL limité aux en-têtes et connexions nommées (R1c), 2493 pour le
JSON R2 restreint, 2799 pour R3 et 2337 pour la table R4. Les 13 cibles sont
retrouvées. Le banc compte 16 cibles avec répétitions, dont certaines
partagent une ligne complète. R1c y reste à 970 tokens comme R1b.

Pour les parcours, le chemin hiérarchique, le port initial et la profondeur
sont publics. Les intermédiaires sont recherchés. R1b reprend les blocs des
noms du chemin. R1c suit les raccordements nommés simples sur une seule
ligne, arrête la recherche sur ambiguïté ou nom manquant et conserve le
préfixe. R2, R3 et R4 fournissent les ports des instances du chemin.
Le suffixe p indique une sélection préalable par continuité des symboles
élaborés. Le moteur réalise donc une partie de la tâche en amont. Il faut
mesurer ce travail avant de conclure sur l'efficacité globale.

| Parcours | R1b | R1c | R2p | R3p | R4p |
|---|---:|---:|---:|---:|---:|
| CV32 opérande | 2274 | 221 | 567 | 618 | 527 |
| CV32 reset | 2427 | 213 | 553 | 601 | 513 |
| CV32 décodeur | 4701 | 168 | 442 | 501 | 422 |
| CVA6 branche | 2781 | 149 | 388 | 448 | 363 |
| CVA6 tampon | 2687 | 147 | 389 | 449 | 363 |
| CVA6 FPU | 3147 | 130 incomplet | 510 | 554 | 461 |
| Cinq cas complets communs | 14870 | 898 | 2339 | 2617 | 2188 |

Les six messages de chaque condition p passent à 2048 tokens. Les six R1c
passent aussi mais le chemin FPU s'interrompt sur fpu_gen. R1b contient
les 15 lignes avec répétitions et passe à 8192. Les cinq autres conditions
R0, R1, R2, R3, R4 dépassent les deux budgets. Aucun résultat de modèle.
L'apport possible de l'élaboration sur la FPU reste à opposer à un sélecteur
syntaxique capable de traiter les scopes generate. Aucune supériorité
générale établie. Les lectures physiques de référence ont été transcrites
après exploration des reçus. Ces données ne sont pas une réserve aveugle.

## Utilisation sans réseau

Reprendre les rapports du workflow cva6-compressed-decoder. Les six reçus
requested, named, routes, controls, route-cost et pilot-plan sont archivés
en JSON dans rtlprep-rq-o8-views. Le plan vérifie 60 empreintes et effectue
une rotation déterministe des conditions, sans équilibrage complet. Le
champ missing_anchor signale les lignes manquantes contrôlées dans les
extraits RTL. Les vues dérivées sont vérifiées par décodage et comparaison
aux enregistrements sources. Chaque message doit être isolé sans corrigé,
dépôt, plan ou conversations annexes.

```sh
python -m scripts.route_pilot reports upstream_cv32e40p_hierarchy upstream_cva6_core --emit operand R4p > message.txt
python -m scripts.route_pilot reports upstream_cv32e40p_hierarchy upstream_cva6_core --score operand < reponse.json
```

Noter chaque étape dans l'ordre et la réussite du parcours entier. Conserver
les abstentions, citations inexactes, invalides, dépassements et résultats
nuls. Avant toute inférence, prévoir une réserve indépendante, le prix de la
construction et de la recherche, l'équilibrage des ordres et les mesures de
latence et de tokens réels (entrée, sortie, raisonnement sans double compte).
Ne jamais assimiler une sélection complète à une réponse correcte.

## #505 · O8-G21 — Préparer les messages isolés et la notation des parcours

Base #504 eb202b6128542d562dea668cc5be74660fed9517. 60 messages rejoués par empreinte. Les cinq parcours communs complets totalisent 898 tokens en R1c et 2 188 en R4p. Le sixième reste incomplet en R1c. Notation testée sur des réponses de contrôle uniquement.

Validation locale, actionlint et pytest (4761 passed, 10 skipped in 22.98s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Qualifier la résolution syntaxique des portées generate, préparer une réserve indépendante et comptabiliser la recherche.
