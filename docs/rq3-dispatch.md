# 7P — Pilote manuel sur GitHub Actions

Suite de la [#432](https://github.com/Antoine310/scientist_parseur/pull/432).
Le fichier autonome `.github/workflows/rq3-pilot.yaml` est réservé aux
déclenchements manuels. Les 50 jobs de CI en .yml restent inchangés.
Aucun déclenchement sur push ou PR. GitHub exige la présence de ce
workflow sur la branche par défaut avant son premier lancement.

## Avant utilisation

- Réserver l'environnement GitHub `rtlprep-rq3` à main dans ses règles
  de déploiement. Restreindre les droits d'écriture du dépôt. Le contrôle
  du workflow seul ne protège pas la clé contre un autre workflow.
  Conserver OPENAI_API_KEY uniquement dans cet environnement.
- Après intégration autorisée, dans Actions → RTLPrep RQ3 public pilot,
  choisir main et le mode par défaut `check` avec le compte Antoine310.
  Ce contrôle confirme uniquement la présence d'une valeur, puis vérifie
  les deux archives publiques de la CI 49835859340 et le triplet.
  Aucun contact avec OpenAI. Expiration annoncée des archives en mars
  2027. En cas d'indisponibilité, arrêter et requalifier les entrées.
- Vérifier les accès modèles, la facturation et le [tarif 7O](rq3-standard.md)
  avant de choisir explicitement `pilot-110592000-nUSD`. Six comptages,
  six générations au maximum, sans reprise automatique. Estimation haute
  conditionnelle de 0,110592 USD pour les générations. Aucun plafond bancaire.
  Une question publique w4-0-B, bras A/B/C pour Sol puis Terra.
- Les relances GitHub sont exclues. Le premier lancement payant doit
  être le seul visible dans l'historique du workflow, même en cas d'échec.
  Ne pas supprimer cet historique. Cette protection dépend de sa rétention.
  En cas d'interruption, rapprocher la consommation du compte avant toute
  nouvelle décision. Aucun lancement des 45 autres messages par modèle.

## Conservation et limites

L'artefact public de 30 jours contient le manifeste de démarrage, les
textes de réponse au corpus public, empreintes et compteurs disponibles,
latences et rapports 7D. Les identifiants de réponse, enveloppes HTTP
et bases SQLite restent sur le runner éphémère. Un incident peut laisser
un export partiel ou absent. Une réponse invalide peut empêcher la
qualification du reçu. Ne pas déduire une absence de dépense.
Traiter les textes exportés comme données non fiables. Conserver les
15 absences par bras séparées du seul essai. Aucun résultat généralisable.

## Validation avant fusion

146 tests ciblés réussis. actionlint 1.7.9 validé. Répétition locale sur
les deux ZIP #432 avec transport remplacé par le simulateur, six réponses
hors schéma attendues, export et correction hors ligne. Contrôle du
refus de doublon, du délai dépassé, des dérives de prix et d'archive.
Aucune validation GitHub du secret ou du dispatch réel à ce stade.
Aucune inférence ni dépense API. Réserve 7E fermée.
