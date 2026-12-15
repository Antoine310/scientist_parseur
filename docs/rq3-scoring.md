# 7D — Notation hors ligne du pilote public

## Contrat fixé avant implémentation

Une exécution couvre une seule répétition d'un seul modèle. Le plan complet
contient 4 variantes × 4 questions × 3 conditions. Les 16 cases de chaque
condition sont appariées, avec 12 valeurs déterminées et 4 abstentions attendues.
Ce sont des emplacements prévus, pas des observations ni 48 unités indépendantes.
Les variantes de développement restent exclues du corpus final.

L'évaluateur privé reçoit les quatre rapports originaux #415 (archive
16832065525), épinglés par SHA-256, et le journal de l'orchestrateur.
L'agent ne reçoit ni les rapports, ni ce document, ni le correcteur.
Le format public est défini dans [la consigne commune](rq3-response.md).
Aucune modification de la question, du RTL, des réponses ou des références
de lignes de #415. Toute expérience utilisant ce format devra identifier cette
consigne supplémentaire et compter son coût dans les trois bras.

| Question | Valeur de référence | Justification structurée exigée |
|---|---|---|
| A | 0 | Chargement seul, complément de zéro puis incrément modulo la largeur |
| B | 0 si clear en dernier, 3 sinon | Les deux écritures dans l'ordre des lignes 10 et 11, chargement de 3, dernière écriture gagnante |
| C | 5 | Aucune écriture, maintien de la valeur connue |
| D | indéterminée | Aucune écriture, historique manquant, deux historiques réalisables avec 0 et 5 dans #415 |

L'oracle des justifications provient de la lecture des lignes 4–11 des
quatre RTL. Les valeurs sont recoupées avec les observations Verilator
d'indices 10, 13, 1 et les témoins 1 et 32 pour D (indices commençant à 0).
Une bonne valeur avec une mauvaise cause reste une bonne valeur et échoue
au critère conjoint. L'abstention ne vaut une réponse exacte que pour D.
Une absence de réponse ne vaut jamais abstention.

Les lignes de référence de #415 sont exigées intégralement pour le critère
strict. Mesurer séparément lignes manquantes, hors liste et inexistantes.
Une ligne supplémentaire réelle, même pertinente pour la largeur, fait
échouer la correspondance stricte sans être étiquetée comme inventée.
Ce score mesure la conformité à un ensemble figé et à une justification
structurée, sans évaluer une explication libre ni prouver un raisonnement
interne. Les lignes seules ne suffisent pas à établir une causalité.

Tout doublon de case, clé inconnue du journal ou mauvais rattachement
au RTL invalide le journal. Les cases absentes, délais dépassés, erreurs
d'intégration, refus de service et réponses mal formées restent visibles
dans le dénominateur. Pas de score pondéré ni d'imputation d'une causalité
fausse en l'absence de réponse exploitable.

## Interface de l'évaluateur

Depuis la racine, dans l'environnement verrouillé du projet, réutiliser les
quatre JSON originaux ou les reproduire une fois dans un nouveau dossier.

```sh
python -m scripts.check_rq_native_pilot "$ORACLE"
python -m scripts.score_rq3_pilot "$ORACLE" "$JOURNAL" > "$RAPPORT"
python -m pytest -q tests/test_rq3_scoring.py
```

Le journal est une liste JSON UTF-8. Chaque objet contient exactement
`variant` (w4-0, w4-1, w8-0 ou w8-1), `question` (A à D), `condition`
(A à C), `source_sha256` du fichier pilot.sv, `status` et `raw`. Une réponse
a le statut `response` et conserve sa chaîne JSON brute, même invalide.
Les statuts `timeout`, `integration_error`, `budget_exceeded` et
`service_refusal` ont un raw nul. Conserver à part les éventuels fragments
de transport. Ne jamais inventer d'entrée pour un essai non réalisé.

Le rapport rq3_pilot_scores_v1 garde l'empreinte du journal, des oracles
et de la consigne attendue. Il ne prouve pas quelle consigne a été envoyée.
Le futur orchestrateur doit sceller ensemble ces identités, les prompts
réellement utilisés, le modèle, la répétition et les coûts. Un journal
vide donne 48 cases manquantes, aucune réponse notée. Les succès sont des
effectifs sur le plan complet. Pour l'analyse conditionnelle, utiliser le
nombre de lignes de statut scored et signaler un dénominateur nul.

Une réponse JSON ambiguë ou de forme incorrecte reste non notée. Les
valeurs numériques fausses, écritures inversées, traces erronées et
citations inexactes d'une réponse bien formée restent notées séparément.
La justification stricte exige simultanément la bonne cause, les écritures
dans l'ordre et les valeurs intermédiaires attendues. Le critère joint ajoute
la valeur finale et les citations exactes. L'abstention justifiée utilise ce
critère joint pour D. Aucun accès aux questions réservées ni notation par LLM.
