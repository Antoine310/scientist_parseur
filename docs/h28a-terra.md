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
