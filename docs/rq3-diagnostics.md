# 7H — Analyse rétrospective du pilote local public

Base [#424](https://github.com/Antoine310/scientist_parseur/pull/424#issuecomment-7755485445),
[protocole et résultats 7G](rq3-local.md). Analyse exploratoire décidée
après observation. Le script reconstruit les requêtes, applique le correcteur
7D inchangé, rapproche les lignes de chaque réponse de l'oracle épinglé
et conserve les coûts des essais tronqués. Avec le paquet public 7G décompressé
et vérifié selon 7G, depuis la racine du dépôt, sans poids ni réseau :

```sh
python -m scripts.diagnose_rq3_local "$PACK/run" "$PACK/conditions" "$PACK/oracle"
```

## Les références ne se corrigent pas par une renumérotation uniforme

Chaque ligne est comptée une fois par réponse complète. Le rappel divise
les lignes requises citées par les lignes requises. La précision les divise
par les lignes citées. Les deux réponses tronquées restent parmi les 48
essais et ne fournissent aucune liste évaluable.

| Condition | Complètes | Requises citées | Manquantes | Superflues dans le fichier | Hors fichier | Précision | Rappel |
|---|---:|---:|---:|---:|---:|---:|---:|
| A RTL | 16 | 1 | 87 | 52 | 0 | 1/53 | 1/88 |
| B avec index | 16 | 88 | 0 | 136 | 48 | 88/272 | 88/88 |
| C avec index et MCP préchargé | 14 | 8 | 72 | 20 | 72 | 8/100 | 8/80 |

Les quatre fichiers ont 14 lignes. A cite 1–3 onze fois et 1–4 cinq fois.
B cite toujours 1–17, ce qui explique le rappel parfait sans sélection
précise. C cite 18, 21, 24 douze fois et 1–32 deux fois. Même en autorisant
un décalage entier différent par réponse, aucune des 46 listes ne coïncide
avec la référence. Pour deux ensembles non vides, seule la différence des
minima peut les aligner. Ce diagnostic ne modifie aucune note.

## Historique et raisonnement

Sur les douze questions D, dix sorties complètes donnent la cause attendue
`unknown_history` et simultanément la valeur 2. La consigne exigeait
`null` et le schéma JSON l'autorisait. Cette observation ne vérifie pas
la grammaire effectivement appliquée par le décodeur. Les deux autres
sorties C atteignent 192 tokens en cours de liste. Aucun préfixe n'est
interprété comme une réponse. Sur les 16 essais par condition, valeur et
justification toutes deux exactes dans 4 cas A, 0 B et 0 C. Ainsi les
citations ne suffisent pas à expliquer les échecs. Score conjoint inchangé.

## Surcoût d'entrée et décision

Sur les mêmes 16 triplets, B ajoute 383 tokens par question à A (+6 128).
C ajoute 1 614 à 1 631 à B (+25 968) et 1 997 à 2 014 à A (+32 096).
Ce sont les écarts des messages complets mesurés par le serveur. Ni coût de
construction ni prix API ne sont inclus. Un modèle, un ordre, un décodage
contraint, quatre variantes corrélées. Aucun effet causal de longueur établi.

Avant d'élargir la campagne, contrôler séparément l'accessibilité de
`null` sous la grammaire réelle, puis préparer une comparaison à budget
comparable des ancres explicites et d'une sélection ciblée de faits.
Maintenir les réponses libres de citer des lignes erronées afin de mesurer
ces erreurs. Conserver 7G, la réserve 7E et les dettes A–K.
