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
