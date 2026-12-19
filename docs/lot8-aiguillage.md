# Lot 8 après H17 · Quelle marge reste-t-il pour choisir une vue ?

**Décision actuelle · reporter l’aiguillage.** [Résultats et limites](#décision-pour-le-lot-8)
· [Comprendre les représentations sur trois modules](representations-rtlprep.md)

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

## Décision pour le lot 8

**Reporter l'aiguillage.** Aucun des trois panneaux n'établit un intérêt
reproductible à qualité comparable et frais inclus. Une recherche de
relations peut encore aider à répondre, en particulier quand elle évite
plusieurs consultations. Garder ce mécanisme distinct de l'ajout de tout
le graphe au texte intégral. Lire le [guide des représentations](representations-rtlprep.md)
pour voir les trois messages sur un cas identique.

[Plan figé 1b8a2fe](https://github.com/Antoine310/scientist_parseur/commit/1b8a2fe).
Le [calcul](../scripts/lot8_margin.py) vérifie les empreintes des trois
sources et conserve les montants entiers. Les chiffres ci-dessous portent
sur les résultats de développement et les tailles, sans nouveau modèle.

### Même RTL, ajouts cumulatifs du lot 7

| Vue sur les 72 questions | Entrée | Minimum unique | Supplément face au RTL | Sortie à économiser si son prix vaut quatre fois celui de l'entrée |
|---|---:|---:|---:|---:|
| RTL seul | 54 162 | 72 | 0 | 0 |
| RTL + index | 138 666 | 0 | 84 504 | 21 126 |
| RTL + index + graphe | 223 230 | 0 | 169 068 | 42 267 |

Les trois minima cumulés, fixe, par cellule et par question, sont égaux
à 54 162. Le résultat tient dans chacune des six cellules et la marge
reste nulle dans les douze retraits d'une lignée sur douze. Le calcul
porte sur les mêmes entrées qu'en [#552](lot7-reserve.md). Le nombre de
tokens de sortie, la qualité des réponses et le coût complet sont inconnus.

À prix d'entrée et de sortie identiques, la compensation en sortie est
égale au supplément en entrée. À un prix de sortie quadruple, l'ajout du
graphe à l'index demande à lui seul 21 141 tokens de sortie évités sur
un passage pour atteindre l'équilibre. Ces scénarios supposent des
entrées entièrement refacturées et aucun frais annexe. Ils ne constituent
ni un tarif réel ni une prévision de comportement.

### CVA6 avec remplacement du texte par les tables H17

| Mesure sur les 12 questions | Minimum fixe F | Minimum par question P | Marge en tokens | Part de F | Cas les plus courts RTL / tables |
|---|---:|---:|---:|---:|---:|
| Original numéroté | 399 442 | 399 176 | 266 | 0,07 % | 1 / 11 |
| Récepteur inclus, numéroté | 490 964 | 487 834 | 3 130 | 0,64 % | 4 / 8 |
| Union numérotée, volume seul | 1 000 321 | 1 000 321 | 0 | 0 % | 0 / 12 |
| Corps original sans numéros | 396 489 | 376 985 | 19 504 | 4,92 % | 7 / 5 |
| Corps avec récepteur sans numéros | 488 011 | 458 941 | 29 070 | 5,96 % | 8 / 4 |
| Corps de l'union sans numéros | 997 368 | 997 368 | 0 | 0 % | 0 / 12 |

Dans le périmètre avec récepteur et numéros, les tables seules économisent
déjà 152 152 tokens face aux 643 116 tokens RTL. **Les 3 130 tokens sont
la marge supplémentaire** en supposant qu'on sache exactement quand
revenir au RTL. Même en distinguant CSR et hors CSR, garder les tables
dans les deux groupes minimise le volume des entrées numérotées en cumul.
Les 12 entrées RTL de l'union dépassent le plafond historique de 110 000.
Aucune comparaison réalisable sous ce plafond sur l'union complète.

Sans numérotation et en excluant les consignes, le coût des corps avec
récepteur s'inverse entre les groupes. Les quatre cas CSR préfèrent les
tables en volume. Sur les huit autres, les 284 659 tokens RTL devancent
les 313 729 tokens de tables. Le minimum par strate égale alors P.
Ce découpage exploratoire repose sur des fichiers partagés et une
convention de citation différente. Sa marge de 5,96 % ne satisfait pas
à elle seule le critère de coût complet du lot 6. Les tables préservent
le rapport H15, dont la fidélité à l'intégralité du RTL reste ouverte.

### Coûts observés dans H12, sans relancer les appels

| Vue historique Terra | Succès conjoints | Entrée | Sortie dont raisonnement | Total | Montant au tarif historique en USD |
|---|---:|---:|---:|---:|---:|
| A, fichiers entiers | 12/12 | 444 598 | 2 447 | 447 045 | 0,456833 |
| B, ciblage par processus | 12/12 | 51 574 | 2 416 | 53 990 | 0,063654 |
| C, faits et extraits | 3/12 | 29 950 | 5 897 | 35 847 | 0,059435 |
| D, ciblage enrichi | 12/12 | 36 094 | 2 386 | 38 480 | 0,048024 |

D minimise les entrées, les tokens totaux et le montant API sur chacune
des douze questions parmi A, B et D. Marge nulle sur ces trois mesures.
Les sorties seules changent de classement. A est le plus court une fois,
B quatre fois et D sept fois. Même avec 155 tokens de sortie évités
(2 231 au lieu de 2 386), changer de vue sur ce seul critère ferait
augmenter le montant API. Les sept réponses non conformes de C restent
des échecs. Les quatre vues totalisent 0,627946 USD au tarif d'alors.
Aucun débit nouveau. Les frais de préparation initiale restent inconnus.
Les tests de H12 portaient sur traces et citations, sur une seule famille
de développement et un passage. D utilisait déjà une sélection de faits.

### Ce que montre le circuit public

Le [contre-exemple de polarité](representations-rtlprep.md) conserve les
mêmes treize signaux et quatorze arêtes. Les deux circuits diffèrent sur
8 064 des 32 768 transitions binaires testées par version. Le rapport
d'expressions du moteur distingue l'opérateur. Les trois vues préservent
aussi le texte d'origine. Ces observations situent la perte dans la
projection des relations lorsqu'on les lit isolément. Il reste à mesurer
si un lecteur gagne à retrouver ponctuellement une expression ou une
ligne RTL au lieu de tout relire.

## Reproduction et contrôle séparé

Le lecteur public reprend les JSON H12 et H17 déjà figés, sans pilote
payant ni nouveau comptage fournisseur. Il laisse le champ privé à null.
Les tests énumèrent les choix sur un petit tableau fictif et vérifient
la marge H17 par différences signées. Le contrôle distinct sur l'hôte
privé a recalculé les regrets face au meilleur total fixe et a retrouvé
les messages via le constructeur original. Il partage le moteur
d'élaboration et les tables de tokens. Une seconde lecture sur la copie
restaurée reproduit le même bilan. Aucune expertise tierce revendiquée.

```bash
python scripts/rtlprep_env.py --verify-lock
python -B -m scripts.lot8_margin >public.json
sha256sum public.json
python -m pytest -q tests/test_lot8_margin.py
timeout 240 python -B -m scripts.lot8_example_check
```

SHA-256 de la sortie publique, saut de ligne compris
`2b2922b6302e79555cdeeaf306775781e17db576f3f8906c27141d560e16edc9`.

Sur l'hôte d'évaluation seulement, utiliser le reçu DRY produit par
[la procédure du lot 7](lot7-reserve.md), les mêmes VAULT, K et OUT.
Le contrôle exclut le temps local variable du reçu et exige les mêmes
empreintes de messages, cellules et coûts. Le programme échoue si une
paire manque ou si une référence dérive.

```bash
timeout 90 python -B -m scripts.lot8_margin --private "$VAULT" "$K" "$OUT" "$DRY" >"$OUT/volume.json"
sha256sum "$OUT/volume.json"
```

SHA-256 avec les agrégats privés
`ffa8f07315f93c4d4ae4f7c2f6839cb2abecd38a50b58625a703055140d144b0`.

## Conditions de réouverture

1. Reprendre le lot 7, revue des oracles, tâche longue, sauvegarde durable
   hors hôte et confinement à vérifier. Geler modèles, tarifs, plafonds et
   autorisation avant appel. Garder les trois classes de la directive #304.
2. Exécuter O8-J sur sessions vierges. Exiger les deux ordres, résultats
   conjoints, abstentions, citations, causalité et sécurité, pour les
   familles CSR et hors CSR. Inclure sorties, temps, construction amortie,
   outils, reprises et effet du cache. Distinguer une consultation
   supplémentaire de l'envoi intégral du graphe.
3. Reconsidérer O9-A si les inversions se reproduisent à qualité comparable
   et si la marge résiste aux retraits de familles après tous les frais.
   Garder le critère exploratoire de 5 % par strate et passage. O9-B et
   O9-C demandent ensuite d'autres familles indépendantes. Ne jamais
   donner au sélecteur le corrigé, les coûts futurs ou la vue gagnante.
