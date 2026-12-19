# H20 · De la couverture des processus à la comparaison contrôlée

## Référence avant mesure

Base [#557](https://github.com/Antoine310/scientist_parseur/pull/557#issuecomment-7868524055).
Conserver les périmètres H19. [Inventaire](../scripts/h20_reference.py)
indépendant du compilateur par identifiant de configuration, population,
instance et ordinal natif. Frontal commun slang 12.1.0. Les occurrences
d'instances distinctes restent distinctes, même à texte identique.

| Périmètre | Processus | always_comb | avec case | avec for | avec for imbriqué |
| --- | ---: | ---: | ---: | ---: | ---: |
| CVA6 RV64, trois instances | 49 | 14 | 4 | 8 | 0 |
| CV32E40P, cœur | 127 | 66 | 52 | 0 | 0 |

Les familles peuvent se recouvrir. Conserver les 96 autres processus hors
du compilateur combinatoire, y compris les 29 Always de CVA6. Pour chaque
always_comb, comparer les écritures trouvées à la visite indépendante du
corps, enregistrer la règle ou le premier obstacle. Ne pas appeler ce taux
une mesure de fidélité. Chaque nouvelle admission devra être confrontée
à un oracle local. Les refus, les mesures H18 et la réserve du lot 7
restent distincts.

Ensuite étendre la grammaire sur les obstacles observés. En l'absence de
boucle imbriquée dans ces deux sous-ensembles, tester ce transfert à part.
Enfin préparer des questions indépendantes avec des témoins brut, ciblé
et structuré, sans inférence ni consultation du corrigé par l'extracteur.

## Mesure H19 avant extension

Référence 62697da. Les 14 processus combinatoires CVA6 donnent deux
règles et douze refus. Les 66 du CV32E40P donnent trois règles et 63
refus. Les cinq compilations sont des candidats. Trois correspondent aux
témoins réels vérifiés en H19. Les deux autres, ALU L338 et IF L212,
n'ont pas reçu cette validation. Les 96 processus hors cible restent
dans le bilan et les 460 refus d'affectations H19 restent séparés.

Le premier obstacle est un case dans 49 refus sur 75 (3 et 46).
Les autres incluent cibles partielles, indices, conversions, expressions,
écritures ambiguës, processus incomplets et défaut non établi. Ce
classement s'arrête à la première limite, sans prétendre recenser les
obstacles masqués. Les 56 processus avec case incluent sept processus
dont le premier obstacle est ailleurs.

Rejouer les deux mesures avec les cinq archives et les sources épinglées
de [H19](h19-controle.md), dans des fichiers de sortie neufs.

```sh
python -m scripts.h20_inventory RAPPORTS CVA6 cva6-rv64 cva.json
python -m scripts.h20_inventory RAPPORTS CV32 cv32e40p cv.json
python -m pytest -q tests/test_h20_inventory.py
```

Le JSON conserve chaque site, son inventaire et son premier refus ou sa
règle. Empreintes des lignes triées par parcours natif, dans l'ordre du
tableau initial.

- `01ccb9fc6c480f34c4154e75013fdcaa9a0b0de9e0e24b05f3dda1de90debfde`
- `a3d1d8b0dcccfffaf521c85f910a732af944b7463dbd5fe6dad51234579d281c`

## Contrat d'extension

Base #558 d5a462c. [Tables manuelles](../scripts/h20_oracles.py) par
valeur de sélection pour quatorze multiplexeurs candidats du CV32E40P,
dont des listes d'étiquettes, des défauts, des tranches et des rotations.
Exiger un sélecteur non signé, des étiquettes constantes distinctes et
une couverture binaire totale. Conserver les labels et leur ordinal.
Les valeurs non spécifiées sans défaut, les motifs joker et les conversions
non vérifiées doivent rester refusés. Réconcilier aussi les processus
non sélectionnés et conserver les résultats H19.

Transfert sur un circuit indépendant de deux boucles de sens opposés
avec lecture d'un temporaire écrit dans le bloc. Vérifier la priorité
de (1,0) devant (1,1), (1,2), (0,0), (0,1), (0,2), puis le repli.
L'inversion finale doit utiliser le dernier temporaire. Inclure les échecs
d'initialisation et des mutants de sélection. Les tests de transfert
ne changent aucun dénominateur CPU.
