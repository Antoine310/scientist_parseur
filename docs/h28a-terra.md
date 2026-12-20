# H28a · Diagnostic public avec Terra Medium

Base [#580 certifiée](https://github.com/Antoine310/scientist_parseur/pull/580#issuecomment-7879013082)
`bdb2d4784d155ac9a238ba6c29554967924ffe3a`. Suite du
[protocole H28](h28-preparation.md) sur données de développement. Les
conditions suivantes sont fixées avant les appels. La réserve indépendante
du lot 7 n’est ni ouverte ni évaluée. O9 reste différé.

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
