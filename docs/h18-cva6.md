# H18 · Pilote API des vues hybrides sur CVA6

## Plan avant génération

Base [#553](https://github.com/Antoine310/scientist_parseur/pull/553#issuecomment-7866000573).
Comparer le coût et la justesse sur quatre entrées locales difficiles du
CVA6 RV64. Exploration sur données de développement. La réserve du lot 7
reste à part. Ce pilote ne remplace ni O8-J ni la revue indépendante.

Même configuration, consigne H13, trois fichiers sources et un seul tour
par condition. A fournit les fichiers complets numérotés et B reprend
le ciblage thématique par processus H13. G reprend les tables complétées
par le RTL sourcé du [lot 3](lot3-hybride.md). H ajoute à G la règle locale
de priorité du [lot 4](lot4-temporalite.md). Le contexte de chaque vue
est constant sur les quatre cas. Les fichiers d'origine sont communs,
les informations livrées diffèrent. Comparer G à H isole l'ajout de cette
règle. Elle explicite directement la logique visée par les deux derniers cas.

- T1 et T2 reprennent les questions 6 et 9 de H13, pointeur sur trois
  fronts puis retour tardif après flush, avec le barème historique.
- T3 et T4 forment une seule paire contrefactuelle. Le bit d'exception
  du port 3 est inversé. Sur les entrées imposées, la boucle combinatoire
  conserve la dernière écriture admissible à la même adresse. L'extrait
  CVA6 O536–547 a été simulé avec Verilator avant les appels. Un oracle
  à priorité descendante et les attentes manuelles concordent, donnée
  19 puis 25, validité 1 dans les deux cas. Aucun présupposé sur la
  faisabilité des collisions dans le cœur entier.

[Questions et empreintes de l'estimation initiale](../benchmarks/h18/preflight.json).
Ce premier fichier conserve le devis local sans appel payant.
[Protocole, comptages du fournisseur et barème complémentaire](../benchmarks/h18/protocol.json).
Ordre ABGH, BGHA, GHAB, HABG. Un lancement au plus par message, sessions
séparées, sans outil, historique, corrigé, troncature d'entrée ni relance
automatique. Terra 6.1 standard medium. Réserver les entrées mesurées
par le fournisseur et les 2 048 tokens maximum de sortie par appel.
[Tarif standard court](https://developers.openai.com/api/docs/pricing/)
vérifié avant envoi, 1 et 5 USD par million de tokens. Estimation locale
313 340 entrées, comptage fournisseur 313 312, provision 0,477152 USD
sous le plafond cumulé autorisé de 0,60 USD. Verrou, réservation SQLite
avant envoi et arrêt sur dérive ou transport incertain. Aucun avantage
de cache supposé.

### Notation fixée

Trois faits par réponse, notation du contenu sur les textes mélangés par
question avant dévoilement des vues et des coûts. Distinguer correct,
erroné et non résolu. Exiger tous les éléments du fait, y compris les
mécanismes demandés. Une assertion contradictoire est une erreur.
Une abstention ou un fait incomplet reste non résolu. Conserver les
échecs de format et troncatures dans les dénominateurs. Une citation
doit appartenir aux lignes recevables et à celles effectivement présentes
dans la vue. Pour G et H, compter les sites directs et les lignes du
complément source. Une enveloppe de processus seule ne suffit pas.
Rapporter à part les trois faits corrects et le succès conjoint exigeant
aussi les trois citations. Pour le contraste T3–T4 exiger les deux succès.
L'opérateur connaît le barème et peut reconnaître un format malgré le
mélange. Aucune validation tierce. Coût calculé à partir de l'usage
retourné, raisonnement inclus une fois dans la sortie. La latence de
génération exclut comptage, pauses et coût de construction des rapports.
