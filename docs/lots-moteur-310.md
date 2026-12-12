# Deux lots moteur après #309

Référence f4af1b2271781e784e82cffcbdc624f14ab4f9ac. Oracles fixés
avant les adaptateurs, sur fixtures propres et corpus immuables.
Numéros indicatifs. Regrouper les jalons qui partagent un oracle et une
même validation. Chaque PR garde les 50 jobs. Aucune clôture de dette
globale par un contrôle local.

## Lot structure et mesure (A/B/C/D/F/G/K)

- PR127-GEN-ARRAY-01 et PR52-HIER-01. Index optionnel avec identité
  d'origine pour array_bounds de #307. Sept instances, quinze ports,
  quinze nets ou variables. Bijection avec les six alias XML et le top.
  Corrompre une seule plage, conserver le top et les trois éléments
  indépendants. Aucun descendant refusé ne reçoit de pointeur. Le graphe
  global garde son refus et le statut reste partiel. Budget du parcours v1.
- Même dette, vectorisation. Pour trois voies de deux puis trois bits,
  le mot de rang j contient les bits W*j à W*j+W-1, élément 3+j
  sur [5:3], 4-j sur [2:4]. Vérifier par Verilator. Refuser les
  recouvrements et les sélections arbitraires. Ne jamais utiliser le rang JSON.
- Fidélité. Sur le complément de #301 les 256 couples de nibbles
  doivent distinguer un complément de la copie et des deux constantes.
  Contrôle C.J de #308 inchangé, une seule polarité reste insuffisante.
- Bilan générique. Rapprocher familles, références, présences et
  observations sans fusionner les configurations. Refuser toute altération
  du dénominateur, des totaux ou du rattachement d'une preuve.

## Lot sémantique (B/C/D/F/K)

PR65-PATH-01 et PR31-EVENT-01. Composer des chemins binaires sur
une chaîne à deux modules. Le premier calcule un complément, le second
échantillonne sous gardes imbriquées. Un second writer du même processus
a priorité. Oracle manuel par table complète des valeurs binaires, puis
simulation de plusieurs fronts. Détecter polarité ou priorité mutée, entrée
absente, cycle combinatoire, alias ambigu et concurrence interprocessus.
Les cycles annoncés devront distinguer valeurs pré-front et post-NBA.
Budget borné, refus explicites. Aucune inférence de causalité globale.

## Revue intermédiaire

Les deux jalons d'index ont partagé le contrôle d'isolation de #310.
Les deux largeurs en #311 complètent la plage scalaire. #312 fournit
un contrôle à deux polarités, sans changer l'observation C.J.
La matrice recalcule les effectifs et contrôle les rattachements déclarés.
Elle ne rejoue ni le frontend ni les simulations. Une référence opaque
reste refusée pour cette comparaison, une vue partielle reste identifiée.

```bash
python -m rtlprep completeness-matrix a/completeness.json b/completeness.json --out matrice.json
```

Six configurations locales, dont deux pour array_words. Les rapports
CVA6 et OpenTitan de transfert restent ceux de référence sans option.
Pas de somme interarchitecture ni de score unique. Pour une même
configuration, utiliser completeness-diff. Poursuivre la composition
sur les ports et les gardes avec une validation dynamique distincte.
Les axes E/H/I/J conservent leurs limites de #309. Les axes A/B/C/D/F/G/K
progressent sur les seuls contrats ci-dessus.

## Oracle du second lot

Sur guard_chain, pre.y et post.d valent 1-source via deux copies
hiérarchiques. À chaque front, si override_i vaut un, choisir alt.
Sinon si enable et allow valent un, choisir 1-source. Sinon garder q.
Les 64 vecteurs codent de poids fort à faible q initial, enable, allow,
override_i, source et alt. Attendre 32 choix alt dont 8 conflits,
8 compléments et 24 maintiens. Un deuxième front applique les cinq
contrôles inversés, à partir de la sortie du premier. Observer également
le front descendant intermédiaire. Aucun reset supposé, initialiser par
une écriture explicite. Refuser les chemins non couverts par le contrat.

### Contrôle temporel supplémentaire

Conserver cinq échantillons par essai (avant front, après, après descente,
après changement de données, après second front). Les paires ne différant
que par source au premier front ont une différence observable sur quatre
paires parmi 32. Au second front les contrôles sont inversés, ce qui
interdit d'attribuer une différence à la seule donnée du premier front.
Contrôler séparément le maintien en remplaçant seulement le deuxième jeu
par cinq zéros dans le modèle, sans compter cette substitution comme simulée.

## Contre-épreuve formelle du second lot

Écart justifié par les 8 conflits de gardes, dont 4 observables dans
la table. Vérifier indépendamment avec le solveur SAT de Yosys la loi
de transition posée avant l'extraction sur guard_chain non modifié.
Q initial libre, contrôles libres à chaque pas, modèle synchrone binaire
à horloge commune. Après deux transitions, exiger zéro discordance
au premier et au deuxième résultat. Un oracle mutant donnant priorité
au premier writer doit fournir une divergence sur un conflit réel.
Aucune assertion de complétude du moteur par cette preuve bornée.

## Revue A–K après les deux lots

Les numéros du plan ont été regroupés selon les oracles partagés.
Les quatre premières PR traitent les cinq objectifs structurels.
Les quatre suivantes traitent les cinq objectifs de composition, dont
une contre-épreuve formelle séparée. Le contrôle #317 porte sur le
RTL de test et sa spécification. Il ne prouve pas l'implémentation Python.

| Axe | Résultat et limite |
| --- | --- |
| A | Refus isolés pour les branches directes. Extension sous hiérarchie complexe ouverte. |
| B | Index et origine de mots, copies et compléments scalaires. Agrégats et expressions générales ouverts. |
| C | Matrice présence × fidélité par configuration. Elle suppose les producteurs de preuves de confiance. |
| D | Six chemins, priorité locale et deux transitions. Pas de course, CDC ou multiwriter concurrent admis. |
| E | C.J reste le témoin à polarité unique. Aucun retrait CPU ajouté. |
| F | 320 observations et SAT borné sur la chaîne. Aucun théorème CPU. |
| G | Deux largeurs et deux sens de tableaux. Transfert des nouveaux chemins à des IP réelles à établir. |
| H | Origines et prédicats sérialisés. Aucun nouvel outil MCP évalué. |
| I | Aucune inférence. Protocole multi-capacité de #305 inchangé. |
| J | Aucune conclusion de sécurité déduite des circuits jouets. |
| K | Oracles préalables, scripts et journaux CI. Recevoir chaque certification sur le head exact. |

Environnement des workflows épinglés. Depuis la racine, dossiers neufs,
chaque commande produit un rapport local indépendant.

```bash
python -m scripts.check_word_arrays reports/words
python -m scripts.check_polarity reports/packed-complement reports/polarity
python -m scripts.check_chain_trace reports/chain-trace
python -m scripts.prove_guard_chain reports/chain-formal
```

Le deuxième appel utilise le résultat du rejeu #301 décrit dans
completude-lots-304-309.md. Le troisième inclut extraction et table.
Le dernier utilise la suite OSS CAD du 18 novembre 2026.

**Suite proposée après revue.** (1) Recenser les refus du modèle scalaire
sur prim_count et une seconde IP épinglée, sans les confondre avec des
absences. (2) Isoler un cône local au milieu des autres processus, avec
inventaire indépendant des writers et mutant de concurrence. (3) Étendre
le modèle aux gardes composées et au reset asynchrone sous prémisses
explicites. (4) Rendre les reçus interrogeables avec vérification de leur
source, de leur domaine et des contre-exemples. Aucun changement de
dénominateur historique ni clôture des dettes PR52-HIER-01,
PR127-GEN-ARRAY-01, PR65-PATH-01 et PR31-EVENT-01.
