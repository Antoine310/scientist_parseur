# O8-G — Les formats comme variables expérimentales

Décision avant mesure. Tester les différences pour pouvoir éliminer les
variantes inutiles. Aucune multiplication des formats publics par défaut.
Conserver les gains nuls, les pertes et les refus. La sélection adaptative
reste une hypothèse RQ4, sans exploitation de la réserve H.

| Condition | Question |
|---|---|
| R0 RTL complet, R1 RTL ciblé | Que coûte la sélection du contexte source ? |
| R2 JSON explicite RTLPrep, R3 JSON compact | Quelle redondance éliminer à faits constants ? |
| R4 table, R5 texte structuré | Que coûte la répétition des noms de champs ? |
| R6 graphe relationnel | Quel effet a la factorisation des extrémités ? |
| R9 hybride | Que coûte un résumé avec relations et extraits source ? |
| R7 AST + DFG, R8 résumés hiérarchiques | À qualifier ensuite sur les expressions et la composition |
| R10 MCP progressif, R11 adaptatif | À étudier après mesure du coût des appels et de la sélection |

#485 schéma commun, #486 sélections et compression, #487 table et texte,
#488 graphe et hybride, #489 lecture indépendante, #490 coûts hors ligne,
#491 CV32E40P, #492 CVA6 RV64, #493 bilan. Première projection de R2
sur les connexions uniquement. Conserver les exports natifs pour référence.

1. Information identique entre vues dérivées. Comparer les enregistrements
   restitués, provenance et refus inclus, avec la projection de départ.
   R0 et R1 sont des témoins distincts. Aucune équivalence au RTL complet.
2. Budget identique de 2 048 tokens cl100k_base par instance. Compter les
   connexions livrées en ordre canonique par préfixe entier, refus séparés,
   métadonnées comprises. Aucune extrapolation au raisonnement d'un modèle.
   Comparer aussi les tailles sans plafond. Aucune optimisation sur les réponses.

Avant toute adoption, vérifier sur questions appariées la structure, la
sémantique, la hiérarchie, la temporalité, le débogage, l'architecture,
la modification, la sécurité et la génération. Mesurer exactitude, fidélité,
abstention, citations, hallucinations et causalité injustifiée, tokens
entrée, raisonnement si disponible, sortie et total sans double compte,
latence, consultations et coût incluant construction. Écarter les variantes
dominées après validation sur données indépendantes. Rester ouvert à un
avantage du RTL ciblé. Aucune inférence dans ce lot.

## #485 · O8-G1 — Figer le protocole et la projection commune des ports

Base #484 15b2cb5954e5b9e40f21baaf6f59a1ed386d069b. Deux profils de 26 connexions au niveau du signal de base. R2 est une projection JSON explicite, sans qualification des sélections à cette étape. Les variantes servent à tester les différences avant sélection.

Validation locale, actionlint et pytest (4708 passed, 10 skipped in 16.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rétablir les sélections et compacter à information constante.

## #486 · O8-G2 — Restituer les indices et factoriser les valeurs par colonne

Base #485 610983cce8e1efbf899a42631342b41a785756c3. Les six sélections de bit par profil sont jointes sous les restrictions F11 du banc. R3 conserve les chemins répétés et mutualise les valeurs par colonne. Aucun transfert de la jointure par ligne aux processeurs.

Validation locale, actionlint et pytest (4709 passed, 10 skipped in 18.62s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Comparer table et texte structuré.

## #487 · O8-G3 — Isoler le coût des libellés en table et en texte structuré

Base #486 f950ad98acddbef61aa1a6c0401cadb0f1ef5a90. R4 partage les noms de colonnes et R5 répète chaque champ. Valeurs JSON échappées, extraits et coordonnées conservés. Comparaison limitée à une projection de ports.

Validation locale, actionlint et pytest (4710 passed, 10 skipped in 18.46s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Introduire relations et extraits mutualisés.

## #488 · O8-G4 — Comparer relations hiérarchiques et résumé avec extraits RTL

Base #487 a9c019002ced36b2d171cf28c0d93613eb55f476. R6 conserve une relation par port, y compris les relations parallèles. Son orientation parent vers enfant ne qualifie aucun flux fonctionnel. R9 référence les lignes RTL et compte les refus.

Validation locale, actionlint et pytest (4711 passed, 10 skipped in 17.23s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Vérifier la réversibilité et les oracles du banc.

## #489 · O8-G5 — Contre-lire les six vues et vérifier les connexions attendues

Base #488 65ba1f282b638c7afb4520cf4eed3c861f09e298. 52 occurrences restituées dans chacune des six vues, 22 faits distincts par profil après projection sur les sites source. Contrôle des expressions et chemins par oracles manuels, extraits vérifiés sur les fichiers épinglés. La réversibilité ne démontre aucune équivalence HDL globale.

Validation locale, actionlint et pytest (4718 passed, 10 skipped in 17.59s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Mesurer séparément le coût et la livraison sous plafond.

## #490 · O8-G6 — Mesurer hors ligne les contextes par instance à budget égal

Base #489 0c9535ad96ad8c747969f7ef198b9060206f6062. 26 consultations, toutes livrent les 52 ports sous 2 048 tokens par instance. R4 totalise 4 672 tokens contre 4 946 en R2 et 5 095 en R3. La compression par colonnes coûte donc davantage sur ce petit banc. R0 complet et R1 lexical par module sont des témoins distincts. Aucune mesure de réponse LLM.

Validation locale, actionlint et pytest (4719 passed, 10 skipped in 15.70s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Transférer sur les 782 ports du CV32E40P.

## #491 · O8-G7 — Réconcilier les 782 ports et mesurer les vues du CV32E40P

Base #490 fd45cd80d38f5100f0874ae672117cfbe9310abc. 23 instances, 760 liaisons et 22 refus dont 5 sans expression. Sous plafond par instance R3 livre 380 lignes dont 20 refus contre 313 dont 16 en R2. Les deux reçus partagent une origine et la cible RTL utilise les localisations connues. Aucune promotion des expressions refusées.

Validation locale, actionlint et pytest (4721 passed, 10 skipped in 17.49s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Rejouer le même protocole sur CVA6 RV64.

## #492 · O8-G8 — Mesurer le transfert aux 403 instances de CVA6 RV64

Base #491 44fc48988f287ff1a0fb509ce4d5c2ce938e46bc. 4 108 ports, 3 165 liaisons et 943 refus dont 88 sans expression. Sous plafond R3 livre 2 416 liaisons et 911 refus contre 2 064 et 805 en R2. Coûts hors ligne uniquement, pas de qualification causale ni de mesure des sorties.

Validation locale, actionlint et pytest (4722 passed, 10 skipped in 16.45s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Consolider les contrastes et les limites sans choisir de format par défaut.

## Lecture des résultats G1–G9

Sommes de tokens de contexte sans plafond, une consultation indépendante
par instance. Les deux dernières colonnes comptent uniquement les liaisons
livrées sous 2 048 tokens par consultation. Les refus consomment du budget
et sont conservés dans le préfixe. Les suffixes omis restent non livrés.

| Vue | Banc × 2 | CV32E40P | CVA6 RV64 | CV32 sur 760 | CVA6 sur 3 165 |
|---|---:|---:|---:|---:|---:|
| R2 | 4 946 | 88 973 | 718 795 | 297 | 2 064 |
| R3 | 5 095 | 64 965 | 461 646 | 360 | 2 416 |
| R4 | 4 672 | 74 000 | 632 042 | 337 | 2 218 |
| R5 | 5 194 | 95 841 | 751 796 | 283 | 2 024 |
| R6 | 4 936 | 74 262 | 492 319 | 337 | 2 307 |
| R9 | 5 050 | 90 169 | 730 151 | 296 | 2 054 |

R3 coûte plus que R2 sur 22 des 26 consultations du banc, une des 23 du
CV32E40P et cinq des 403 de CVA6, avec deux égalités sur CVA6. La taille
et la répétition des valeurs sont des hypothèses explicatives à isoler.
Aucune sélection automatique. Pour la suite retenir R2 comme contrôle et
confronter en priorité R3 et R4 aux sources sur des questions indépendantes.
N'ajouter une variante que pour tester une hypothèse discriminante.

Pour reproduire, suivre le bloc Compare experimental port representations
du workflow cva6-compressed-decoder avec les reçus épinglés. L'archive
rtlprep-rq-o8-views conserve les fils sérialisés du banc, les prix et les
empreintes des projections CPU. Rejouer le bilan avec
`python -m scripts.port_balance reports/rq-o8-views`.

Les projections CPU préservent les attributs des ports directs, dont
largeur et signe si disponibles, et la ligne physique indiquée. Une ligne
peut être incomplète. Aucun ajout de connectivité par simple voisinage.
Les reçus natifs et aval ont une origine commune. Le lecteur séparé valide
les octets reconstruits face à l'empreinte de projection, sans prouver
l'exhaustivité de l'élaboration. R0 compte les fichiers du manifeste dans
une enveloppe JSON. R1 est lexical par module sur le banc, assisté par les
sites connus sur CPU. Ne pas agréger ces témoins ni supposer que les fichiers
ciblés suffisent. Le coût des questions, du calcul des vues et des réponses
reste à mesurer. Les mesures ne justifient aucune conclusion sur les LLM.

## #493 · O8-G9 — Réconcilier coûts, refus et omissions des six vues

Base #492 537dcfd44416b8a819e29b44285956dd877dd8c9. R3 coûte davantage que R2 sur 22 des 26 consultations du banc, une sur 23 sur CV32E40P et cinq sur 403 sur CVA6. Les économies cumulées CPU de 27,0 % et 35,8 % concernent le contexte seul. Aucun gain de raisonnement établi.

Validation locale, actionlint et pytest (4723 passed, 10 skipped in 17.10s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Isoler taille et répétition puis comparer les candidats utiles aux sources sur questions indépendantes. RQ4 différée.
