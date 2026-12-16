# 7O — Sol et Terra en mode synchrone

Base [#431](rq3-api.md). Gel avant développement du transport. Aucun
accord de dépense ni accès au compte API présumé. En validation, serveur
local factice seulement. Réserve 7E fermée. Aucun autre modèle, Batch,
outil, historique, réponse préchargée ou service accéléré.

## Plan de comparaison

Même niveau de raisonnement medium et mêmes 48 messages publics 7M pour
chaque modèle. Placer d'abord le triplet de priorité simultanée w4-0-B
dans l'ordre A/B/C, puis conserver l'ordre relatif des 45 autres messages.
Les trois essais techniques font partie des 48 si le contrat reste fixe.
Ne jamais choisir le modèle suivant sur le résultat du premier.
Critère conjoint 7D inchangé, 16 dénominateurs par bras, compteurs
d'entrée, sortie, cache, raisonnement et temps séparés. Une sortie
incomplète reste facturable et hors correction. Un refus est conservé.

## Oracle de tarif et bornes

Relevé de la [tarification standard](https://developers.openai.com/api/docs/pricing/)
le 16 décembre 2026 pour les contextes courts, en USD par million de tokens.

| Modèle | Entrée | Lecture du cache | Écriture 30 min | Sortie |
|---|---:|---:|---:|---:|
| [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol/) | 2 | 0,10 | 2,50 | 10 |
| [gpt-6.1-terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra/) | 1 | 0,05 | 1,25 | 5 |

Selon la [documentation du cache](https://developers.openai.com/api/docs/guides/prompt-caching/),
le mode explicit sans point de cache désactive lectures et écritures.
Demander ce mode pour comparer les bras sans effet de préchauffage.
Refuser la continuation sur toute activité de cache rapportée.
Exiger le contrôle [input_tokens](https://developers.openai.com/api/docs/guides/token-counting/)
avant génération. Les bornes proposées sont 2 048 tokens en entrée
et 2 048 en sortie, raisonnement inclus. Pour 3 puis 48 générations
par modèle, au tarif standard ordinaire, sans taxe ni supplément :

| Modèle | Trois (USD) | 48 (USD) |
|---|---:|---:|
| Sol | 0,073728 | 1,179648 |
| Terra | 0,036864 | 0,589824 |
| Ensemble | 0,110592 | 1,769472 |

Ces bornes supposent le respect des limites, des tarifs et du profil
par le service. Hors coûts éventuels du comptage, change, frais annexes
et construction RTLPrep. Une vérification postérieure ne peut annuler
une dépense. Revérifier modèle, tarif, cache et accès avant tout envoi réel.
