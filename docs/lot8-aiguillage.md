# Lot 8 après H17 · Quelle marge reste-t-il pour choisir une vue ?

## Contrat avant les nouveaux calculs

Parent [#552 certifiée](https://github.com/Antoine310/scientist_parseur/pull/552#issuecomment-7865449951).
Les résultats agrégés du lot 7, de H12 et de H17 sont déjà connus.
Ce [plan](../benchmarks/lot8/plan.json) fixe une analyse rétrospective
des marges avant leur calcul. Aucune nouvelle hypothèse confirmatoire.
Aucun appel de modèle, aucun apprentissage et aucun aiguillage en production.

**Question.** Même avec une connaissance parfaite des tailles après coup,
combien pourrait-on économiser en changeant de vue à chaque question
par rapport à la meilleure vue fixe du même ensemble ?

Pour chaque panneau, sur les mêmes questions et pour une grandeur à la fois,
appeler F la plus petite somme obtenue en gardant la même vue. Appeler P
la somme des minima par question. La marge absolue vaut F − P et sa part
relative (F − P) / F. Un coût supplémentaire de sélection égal à la marge
annulerait le gain. Compter les ex æquo à part. Ne supprimer aucun échec.
Un calcul après coup sous-estime le coût d'un choix réel. Il ne propose
aucune règle et n'utilise aucune annotation pour orienter une question.

- **[Lot 7](lot7-reserve.md).** Reconstituer les 216 messages sans lire les
  réponses pour décider du coût. Vérifier leurs empreintes et le bilan de
  la #552. Ventiler les 72 triplets par tâche et strate. Comparer les
  minima par cellule et par question. Recalculer F et P après retrait de
  chaque lignée entière. Examiner séparément combien de tokens de sortie
  devraient être évités pour compenser les ajouts, à prix relatif fictif
  1 puis 4, sans cache ni frais. Aucun identifiant privé publié.
- **[H17](h17-cva6.md).** Reprendre les 12 questions CVA6 par périmètre et
  conserver les quatre cas CSR dans le bilan. Définir la strate par les
  fichiers du périmètre original, même quand tous sont livrés dans l'union.
  Comparer aussi les corps seuls sans numérotation face aux tables.
  Distinguer les volumes théoriques hors plafond des comparaisons admises.
- **[H12](h12-cva6.md).** Conserver les 48 résultats du pilote historique.
  Pour la comparaison à score conjoint identique, A, B et D avaient 12/12.
  Garder les 3/12 de C et ses coûts visibles séparément. Distinguer
  entrée, sortie, total et montant au tarif historique. Les sorties
  incluent le raisonnement. Ne pas additionner des minima obtenus
  indépendamment sur plusieurs grandeurs.

Ne pas mélanger ces panneaux. L'égalité d'un score historique ne vaut
pas l'égalité de qualité au sens d'O8-J. Il manque en particulier les
passages appariés par famille, les justifications évaluées et les coûts
complets. Le [contrat RQ4](objectif-9-aiguillage.md) reste conditionnel.
Le seuil exploratoire du lot 6 concerne le coût complet à qualité
préservée, jamais les seuls tokens d'entrée.

## Essai public de lecture des trois vues

Après le premier calcul, ajouter un exemple pédagogique séparé des
populations. Prédiction avant simulation sur les [trois modules fictifs](../scripts/lot8_example.py).
Pour un mot entier d de 0 à 255, hors reset, charger le quotient entier
de d par quatre si le reste vaut 1. Sinon garder la valeur antérieure.
Sous reset, attendre zéro même avec une demande. Pour un témoin modifiant
uniquement la polarité du blocage, attendre le chargement pour le reste 3.
Tester pour chaque version les 64 états précédents et les 256 mots,
plus le reset et la séquence de huit mots de l'exemple. La lignée,
les questions et les dénominateurs du lot 7 restent inchangés.

Comparer l'index et les arêtes exposées sur les deux versions. Même en cas
d'égalité de ces projections, les trois messages complets conservent le
RTL et doivent donc différer. N'en déduire aucune limite générale sur
les autres rapports d'expressions et de gardes du moteur.
