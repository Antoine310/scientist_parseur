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
