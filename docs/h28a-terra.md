# H28a · Diagnostic public avec Terra Medium

Base [#580 certifiée](https://github.com/Antoine310/scientist_parseur/pull/580#issuecomment-7879013082)
`bdb2d4784d155ac9a238ba6c29554967924ffe3a`. Suite du
[protocole H28](h28-preparation.md) sur données de développement. Les
conditions suivantes sont fixées avant les appels. La réserve indépendante
du lot 7 n’est ni ouverte ni évaluée. O9 reste différé.

> **Lecture rétrospective du 20 décembre 2026.** Les [deux références de coût](#comparaison-par-groupe)
> distinguent l’aide à la localisation de la représentation. Les identifiants,
> données et critères du protocole initial restent inchangés.

## Contrat et budget

L’autorisation du mainteneur couvre exclusivement ce plan avec
`gpt-6.1-terra`, effort medium, Responses standard, 2 048 tokens de
sortie au plus par appel, raisonnement compris. Plafond de 136 générations
au total et de 2 USD au tarif API. Aucune autre inférence, y compris
en cas de réponse invalide. Pas de relance automatique. Ni Sol ni fusion.
[Tarif OpenAI](https://developers.openai.com/api/docs/pricing/) vérifié
le 20 décembre 2026. Pour chaque requête courte, 1 USD par million de
tokens d’entrée et 5 USD par million de tokens de sortie. Ne compter
aucune réduction de cache. Plan sans écriture de cache explicite.
Hors taxes, change et coût de calcul local. Solde et facture inconnus.

Les 66 textes sont verrouillés par le manifeste
`d6fb29962e62269a5424e82fa47a1886f470d0a06e648080d2c28fa31643e118`.
Ne donner à chaque session que son message. Séparer chaque essai par
son identifiant opaque dans les métadonnées de requête, identifiant
vérifié au retour, sans modifier le texte. Deux passages complets, ordre
inverse des quatre bras pour chaque question au deuxième passage.
Services d’outils, historique, stockage demandé, troncature d’entrée
et génération en arrière-plan désactivés. Conserver les deux replis
R et F même quand ils ont le même texte.

Compter les entrées auprès du fournisseur pour chaque texte distinct
avant toute génération. Additionner les réservations pour les 136 essais,
répétitions incluses. Refuser avant envoi si l’ensemble ne tient pas
dans le budget. Inscrire la réservation de chaque requête avant émission,
sous verrou. Arrêter si l’état de transport est incertain, si l’identité
ou les compteurs divergent ou si une dépense sort du contrat. Vérifier
les reçus bruts en privé. Ne publier ni identifiant privé, ni secret,
ni source officielle dans le dépôt. Conserver un relevé de résultats
sans identifiants fournisseur pour le contre-audit.

## Lecture fixée avant découverte des réponses

- Unité descriptive primaire, la question, avec deux répétitions.
  Distinguer les huit petits circuits, les trois cas locaux CVA6,
  les trois questions LSU et les trois SRAM. Ne pas traiter les
  136 réponses comme des problèmes indépendants.
- Appliquer le barème gelé de #580. Mesurer séparément la conformité
  de format, les valeurs, la seconde complétion si elle est demandée
  et les lignes. Rapporter l’accord conjoint mécanique. Une correspondance
  mécanique attend toujours une relecture des explications. Conserver les
  citations supplémentaires et les erreurs de forme.
- Relire les justifications par question sans afficher format d’entrée,
  passage ni prix. Exiger une explication compatible avec les contrôles
  pertinents et les lignes observées, sans causalité indue. Pour les
  deux questions indéterminées, exiger explicitement la dépendance au bit
  inconnu. Distinguer explication adéquate, insuffisante ou erronée.
  L’opérateur peut reconnaître une vue. Ce jugement n’est pas une
  expertise indépendante externe.
- Garder au dénominateur les refus, troncatures et erreurs. Réconcilier
  les réponses, coûts et emplacements manquants. Comparer les résultats
  appariés par passage contre A et B et les encodages R/F ou P/Q.
  Signaler les gains et pertes dans chaque sens ainsi que les résultats
  nuls. Publier entrées, sorties, raisonnement inclus, total, latence
  et coûts. Séparer le contexte connu du travail réel de localisation.
  Aucun test de supériorité globale ni décision d’aiguillage.

## Vérification préalable

Le [manifeste public de coûts](../benchmarks/h28a/protocol.json) fige les
positions, les empreintes des textes et des corps, l’ordre et les
comptages fournisseur des textes, réutilisés pour leurs répétitions.
SHA-256 `82a7858b0a37e4e460187ea51a39b5772ac57a40c466e956443d8b24a0d9401f`.
Le comptage seul a nécessité le proxy HTTPS configuré dans le Cloud
après une connexion directe indisponible. Aucun appel de génération
dans cette étape. Les réponses aux requêtes de comptage sont privées.

| Contrôle | Mesure |
|---|---:|
| Textes distincts | 66 |
| Essais après répétition | 136 |
| Entrées estimées avec cl100k_base | 390 240 |
| Entrées comptées par le fournisseur | 387 460 |
| Maximum pour une entrée | 28 259 |
| Sorties réservées, raisonnement inclus | 278 528 |
| Provision totale au tarif plein | 1,780100 USD |

Le [registre](../scripts/h28a_ledger.py) n’expose aucun client
payant. Le transport privé utilise uniquement le point d’accès officiel
Responses en HTTPS, sans redirection. Chaque corps est vérifié contre
le protocole. Les métadonnées distinguent les répétitions d’un même
texte. Journal SQLite synchronisé sur disque avant appel. Validation
de la liaison à la réponse par écho du numéro opaque, identité du
modèle et paramètres, unicité des réponses et intégrité des reçus.
La vérification s’appuie sur le transport TLS et le registre local.
Elle ne constitue pas une attestation cryptographique du fournisseur.

232 tests locaux H28 et RQ3 réussis. Une répétition fictive intégrale
sur les corps réels a été arrêtée à 71 puis reprise jusqu’à 136.
Relecture à froid identique. Un timeout simulé après réservation
bloque la reprise. Un dépassement de provision, une réponse réutilisée
ou croisée et un reçu modifié sont refusés. Les coûts fictifs et
réponses factices sont exclus des résultats expérimentaux.

```sh
python -m pytest -q tests/test_h28* tests/test_rq3*
```

La commande de test n’accède à aucun fournisseur. Pour reconstruire les
corps en local après H28, donner le répertoire du manifeste et des
messages à `scripts.h28a_ledger.prepare`. Garder le registre privé et
ne jamais créer une seconde campagne à partir de la présente autorisation.

## Exécution et grille de relecture

Suite de [#581](https://github.com/Antoine310/scientist_parseur/pull/581)
sur le même contrat. Le premier essai réel a été comptabilisé dans les
136 avant reprise au deuxième. Les tests de transport fictif sont dans
un autre registre. Aucun démasquage des réponses par format avant la
revue des justifications. Les coûts cumulés servent exclusivement au
suivi du plafond. Aucun arrêt ni sélection sur l’exactitude observée.

Grille d’examen des réponses, complémentaire au barème mécanique.
Évaluer la justification indépendamment de la correspondance des listes.
Conserver tous les écarts bruts. Une reformulation valide dans une
liste peut échouer au contrôle exact. Ne pas modifier ce score.

| Famille | Élément de raisonnement à vérifier |
|---|---|
| Mux, casez | Correspondance des branches et de la valeur, inversion éventuelle |
| Écritures successives | Priorité de la dernière écriture applicable, défaut |
| Temporaire | Dépendance à la condition et à la valeur temporaire, inversion éventuelle |
| CV-X-IF | Liaison directe entre champs sans supposer la présence réelle de l’extension |
| FLU | Conjonction des deux signaux de disponibilité |
| Multiplication | Distinction des trois cas et conservation de l’initialisation pour MULHSU |
| LSU et OBI | Masque et décalage, effet du désalignement sur l’adresse, requête et acquittement séparés |
| SRAM | Tranches, autorisation par octet et chronologie de la donnée lue avant puis après écriture |

Séparer les assertions fausses, les explications trop partielles et
les justifications suffisantes. Une fausse affirmation annexe sur le
fonctionnement suffit à invalider la justification. Pour les deux
questions incomplètes, une explication qui impose une valeur à l’entrée
manquante est invalide. Examiner les références supplémentaires contre
les lignes livrées. Rendre ces décisions auditables. Aucune inférence
d’un comportement architectural complet ou d’un effet causal général.

## Résultats réels du 20 décembre 2026

**136 réponses, 387 460 tokens en entrée, 47 311 en sortie dont 30 126 de
raisonnement, soit 434 771 au total et 0,624015 USD** au tarif standard.
Coût des entrées 0,387460 USD et coût des sorties 0,236555 USD. Cache
retourné nul. Premier passage 0,308020 USD, second 0,315995 USD. Aucun
refus de service, dépassement de longueur ou envoi incertain. Aucun
autre appel justifié par les 1,375985 USD non utilisés sur l’autorisation.
La médiane des durées client est 5,812 s. Elle inclut une pause programmée
de 650 ms par requête et le transport. Le calcul des vues H27, leur
sélection et le précomptage hors génération sont distincts.

Les 136 avis ont été figés avec les textes dans `01927fc` avant la
publication de l’ordre des réponses. Relecture sans affichage des bras
ni des prix, par groupes au fil des arrivées. L’ordre prévu était public,
une vue ou un passage pouvait donc être reconnaissable. Un seul opérateur.
Les requêtes et reçus privés ont été rapprochés par deux chemins de
lecture, dont [une seconde vérification](../scripts/h28a_receipts.py)
des paramètres, du corps, des métadonnées et des totaux. Les deux
lectures partagent le décodeur des réponses. Un autre calcul sans
import du moteur retrouve les valeurs attendues en redécoupant les
stimuli, les lignes, les coûts et les 16 groupes. Pour le score conjoint
il réutilise les avis de l’opérateur.

### Comparaisons par famille

V désigne toutes les valeurs requises, seconde complétion comprise.
L mesure les citations et VL leur accord avec les valeurs. J ajoute la
justification suffisante. La colonne 2× compte les questions avec J
aux deux passages. Toutes les mesures de tokens portent sur les usages
retournés. Les coûts sont en USD et les médianes en secondes.

| Groupe | Vue | N | V | L | VL | J | 2× | Entrée | Sortie | Dont raisonnement | Total | USD | Médiane |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Circuits | A | 16 | 16 | 16 | 16 | 15 | 7 | 4 654 | 4 408 | 3 172 | 9 062 | 0,026694 | 4,984 |
| Circuits | B | 16 | 16 | 16 | 16 | 9 | 3 | 4 190 | 5 119 | 3 882 | 9 309 | 0,029785 | 5,717 |
| Circuits | R | 16 | 14 | 14 | 14 | 13 | 5 | 4 412 | 4 491 | 3 282 | 8 903 | 0,026867 | 4,972 |
| Circuits | F | 16 | 14 | 14 | 14 | 14 | 6 | 4 374 | 4 718 | 3 527 | 9 092 | 0,027964 | 5,072 |
| CVA6 local | A | 6 | 6 | 6 | 6 | 5 | 2 | 81 368 | 1 020 | 247 | 82 388 | 0,086468 | 4,477 |
| CVA6 local | B | 6 | 6 | 6 | 6 | 5 | 2 | 1 652 | 1 116 | 426 | 2 768 | 0,007232 | 3,990 |
| CVA6 local | R | 6 | 6 | 6 | 6 | 6 | 3 | 1 780 | 1 742 | 1 045 | 3 522 | 0,010490 | 6,065 |
| CVA6 local | F | 6 | 6 | 6 | 6 | 6 | 3 | 1 570 | 1 512 | 852 | 3 082 | 0,009130 | 5,831 |
| LSU et OBI | A | 6 | 6 | 6 | 6 | 6 | 3 | 63 922 | 1 844 | 815 | 65 766 | 0,073142 | 6,559 |
| LSU et OBI | B | 6 | 6 | 6 | 6 | 5 | 2 | 25 480 | 2 361 | 1 275 | 27 841 | 0,037285 | 7,265 |
| LSU et OBI | P | 6 | 6 | 6 | 6 | 6 | 3 | 30 814 | 1 801 | 760 | 32 615 | 0,039819 | 5,899 |
| LSU et OBI | Q | 6 | 6 | 6 | 6 | 6 | 3 | 29 752 | 1 655 | 707 | 31 407 | 0,038027 | 5,171 |
| SRAM CVA6 | A | 6 | 6 | 6 | 6 | 6 | 3 | 42 256 | 3 640 | 2 313 | 45 896 | 0,060456 | 8,592 |
| SRAM CVA6 | B | 6 | 6 | 6 | 6 | 5 | 2 | 25 840 | 3 496 | 2 182 | 29 336 | 0,043320 | 8,544 |
| SRAM CVA6 | P | 6 | 6 | 6 | 6 | 6 | 3 | 33 232 | 4 110 | 2 760 | 37 342 | 0,053782 | 8,549 |
| SRAM CVA6 | Q | 6 | 5 | 6 | 5 | 5 | 2 | 32 164 | 4 278 | 2 881 | 36 442 | 0,053554 | 10,058 |

A livre les fichiers numérotés et B les extraits choisis à l’avance.
Les cas locaux comparent R, équations avec provenance, et F, gardes de
valeur et de ligne mutualisées. Les chaînes comparent P, écritures et
contrôles partagés, et Q, leur forme lexicalement compactée. Les fils et
les parties séquentielles sont conservés dans les extraits des chaînes.
Les contrastes R/F et P/Q isolent mieux la forme de représentation.
Les écarts face à A incluent une sélection de contexte.

### Ce que montrent les paires

- **A et B atteignent chacun 34/34 pour VL.** Aucune solution nouvelle
  apportée par RTLPrep sur cette mesure. Plafond sur les témoins.
  L’ensemble des réponses contient 131 accords VL, 132 listes de
  citations conformes et 118 succès conjoints. Deux questions à bit
  inconnu, 15/16 accords VL et 14/16 conjoints. Les 24 réponses SRAM
  contiennent des citations supplémentaires recevables. Les lignes S56,
  S59, S61, T52 et M150 documentent l’initialisation et la propagation
  du masque, le retour et la sélection des octets.
- **Circuits.** Au premier passage R et F donnent une seule valeur sur
  `state0` et `wild0` en interprétant les quatre stimuli comme quatre
  champs simultanés tronqués. Les quatre réponses deviennent correctes
  au deuxième passage. Les deux replis R et F de `wild0` et de `wild1`
  sont identiques par question. Sur `wild1` au premier passage R et F
  ont pourtant des justifications différentes. Ces variations limitent
  toute attribution au format. Face à B, F obtient six gains et une
  perte pour J, mais deux pertes et aucun gain pour VL.
- **Portée du fragment.** Sept réponses B et une R sur les petits
  circuits déclarent ou laissent entendre que `monitor` n’est pas
  piloté. Le second processus de la source complète le pilote sans
  effet sur `y`. La lecture stricte de ces assertions sans borne
  explicite inclut un cas ambigu sur `mux0`. La gravité dépend du
  périmètre accordé à la réponse. Publier VL séparément de J évite
  d’assimiler ces écarts à une erreur de calcul de `y`. Les cinq
  explications classées partielles sont aussi conservées. Pour J,
  chaque explication partielle ou erronée suffit à exclure une réponse.
- **CVA6 local.** F économise 82 entrées face à B mais consomme 396
  sorties de plus, dont 426 tokens de raisonnement supplémentaires.
  La facture estimée augmente de 26,24 %. Les six VL sont corrects
  dans chaque vue. Un gain de J face à B provient d’une explication
  du multiplicateur qui ne décrit pas explicitement MULH.
- **LSU et OBI.** Q demande 4 272 entrées de plus que B mais économise
  706 sorties, soit 29,90 % des sorties. Surcoût résiduel de
  0,000742 USD (+1,99 %). Les six VL sont corrects dans chaque vue.
  Le gain de J sur B provient d’une justification incomplète du masque.
  Q revient moins cher sur trois des six paires, avec inversion de la
  direction du gain entre passages pour chacune des trois questions.
- **SRAM.** Q cite les bonnes lignes mais place `99` à l’octet huit
  au lieu de `88` pour `sram2` au premier passage, y compris dans
  l’alternative. Le deuxième passage réussit. Les réponses Q coûtent
  23,62 % de plus que B. Pour J, une perte et un gain face à B.
  Ce gain tient à une ambiguïté entre bits de masque et octets de
  données, classée partielle dans B.
- **Recherche exploratoire de cas favorables.** Sur `mux1`, tous les
  J de B, R et F sont corrects aux deux passages et R et F coûtent
  moins à chaque passage. Total B 0,003486 USD, R 0,002915 USD et F
  0,003167 USD. Le même critère pour `wild1` avec F porte sur un
  repli textuel. Aucun avantage de coût constant aux deux passages
  avec ce critère sur les deux chaînes par rapport à B. À l’inverse,
  Q réduit le coût face à A de 48,01 % sur le LSU et 11,42 % sur la
  SRAM. L’économie face au fichier entier ne suffit pas à démontrer
  un avantage propre à la structure.

### Comparaison par groupe

Relecture selon la [feuille de route](roadmap-objectifs-8-9.md). **A** fournit
les fichiers entiers (RTL-Fichiers). **B** fournit les extraits choisis à
l’avance (RTL-Blocs). **R et F** décrivent les blocs locaux, avec les deux
replis historiques. **P et Q** transforment certains processus dans les
[plages présélectionnées](../scripts/h28_contexts.py) des chaînes. Ces quatre
vues relèvent de RTLPrep-Blocs. Aucun bras H28a n’évalue RTLPrep-Fichiers
autonome ou la recherche automatique.

Écart du coût API estimé sur les usages reçus, sorties incluses, égal à
`100 × (somme des coûts de la vue / somme des coûts du témoin − 1)`.
Une valeur négative indique une économie. Les deux passages sont inclus.
On reprend F pour les cas locaux et Q pour les chaînes, y compris les
résultats défavorables. Les autres vues restent dans le tableau complet.

| Groupe | Vue | Face à A, fichiers | Face à B, blocs | Succès avec justification, vue / A / B |
|---|---|---:|---:|---|
| Petits circuits | F | +4,76 % | −6,11 % | 14 / 15 / 9 sur 16 |
| CVA6 local | F | −89,44 % | +26,24 % | 6 / 5 / 5 sur 6 |
| LSU–OBI | Q | −48,01 % | +1,99 % | 6 / 6 / 5 sur 6 |
| SRAM | Q | −11,42 % | +23,62 % | 5 / 6 / 5 sur 6 |

Sur CVA6 local, F coûte 0,009130 USD, contre 0,086468 USD pour les fichiers
et 0,007232 USD pour les blocs. Les mêmes réponses servent aux deux
calculs. La localisation manuelle et la construction sont hors tarif
API. Le contraste avec A cumule sélection et transformation. Avec B,
la localisation est fournie aux deux méthodes. R/F et P/Q isolent mieux
les variantes d’encodage. Aucun de ces écarts ne mesure le coût complet
d’un système qui doit trouver seul le bon contexte. Les scores de
justification et les erreurs SRAM interdisent de supposer la qualité égale.

### Reproduire sans nouvel envoi

Lancer `python -m scripts.h28a_results` hors ligne pour reconstruire
les totaux, les paires gagnantes et perdantes, les deux passages et
les sous-groupes. [Usage](../benchmarks/h28a/usage.json) associe
les essais aux [réponses](../benchmarks/h28a/answers.json) et aux
[avis](../benchmarks/h28a/review.json) par empreinte. Pour une
nouvelle lecture masquée, utiliser les réponses seules, sans ordre
ni coût. Conserver les notes d’origine. Les vérifications privées
supplémentaires nécessitent le journal original et les messages
régénérés par H28. Aucun besoin de renvoyer les questions.

| Fichier | SHA-256 |
|---|---|
| answers.json | `7cfabf85ccb9405d662eb9f498c394f5cf7e04af65a5806f8ffa81eb12e9a3be` |
| usage.json | `3bd7bda6024c472cf7a4f231b5f8c25b16b3d84a9193ca1b1c98eb310f3cd59d` |
| review.json | `2cbc44ed0b87faa8681f1fe194f84863611f67b720ab52c34d7199b510587595` |

Les questions, les deux passages et les occurrences des mêmes circuits
sont liés. Aucun test de supériorité sur ces observations. La provenance
d’un fragment et les limites des signaux hors sélection, le coût de
localisation et les tâches intermodules discriminantes restent à étudier.
Pour les futurs essais, rendre explicites les dimensions des stimuli et
la portée des omissions sans modifier la campagne présente. Réserve
maintenue fermée. Aucune règle O9 dérivée de ces réponses.

### Statut des vérifications

461 tests H20, H25 à H28, RQ3 et lot 7 réussis puis 5 405 tests sur la
suite locale avec les deux corpus épinglés. Tous les coûts, statuts et
liaisons aux réponses ont été recomptés sans génération. Le certificat
de [#581](https://github.com/Antoine310/scientist_parseur/pull/581#issuecomment-7885416896)
documente la qualification opérationnelle préalable et le rejeu CI du
collecteur hors ligne. Les appels réels ont débuté après les tests
locaux de #581 pendant sa CI. Consulter [#582](https://github.com/Antoine310/scientist_parseur/pull/582)
pour le contrôle CI des résultats et les empreintes des archives.
