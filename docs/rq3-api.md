# 7N — Répétition du banc API sans facturation

Base [#430](rq3-manual.md). Contrat avant implémentation. Réutiliser
l'ordre et les 48 messages A/B/C de 7M sans accès à 7E. D reste à part.
Une requête indépendante de forme OpenAI Responses par message. Aucun
historique ni outil, stockage demandé désactivé. Le fournisseur simulé
ne reçoit ni référence, ni étiquette de bras, ni chemin de fichier.
La CLI de cette étape ne doit ouvrir aucune connexion ni lire de clé.
Le modèle, son tarif réel et l'autorisation de dépenser restent à fixer.

## Oracle comptable synthétique

Unité entière de calcul, milliardième de dollar fictif (nUSD).
Pour une entrée ordinaire, une entrée en cache et une sortie, tarifs
respectifs 1 000, 250 et 4 000 nUSD par token. Limites fictives
4 096 en entrée et 512 en sortie. Réservation avant envoi au tarif
plein sans cache, soit 6 144 000 par demande et 294 912 000 pour
48 demandes au pire. Une demande avec 1 000 tokens d'entrée dont 200
en cache et 100 en sortie dont 40 de raisonnement vaut 1 250 000.
Le raisonnement est inclus dans la sortie. Cumul attendu 60 000 000.
Avec 7 394 000 disponibles, deux envois sont possibles et le troisième
est refusé. Avec 6 143 999, aucun envoi. Réserver sur les bornes, jamais
sur la moyenne. Aucun de ces nombres n'est un tarif fournisseur.

## Refus et reprise

Figer les requêtes, le fournisseur, les paramètres, les tarifs et le
plafond. Persister la réservation avant chaque appel, puis le reçu
avant le suivant. Reprise seulement sur préfixe cohérent. Bloquer
sur demande incertaine, réponse dupliquée, modèle différent, usage
incohérent ou absent, profil modifié et journal altéré. Une sortie
tronquée ou refusée avec reçu exploitable reste comptabilisée.
Un détail de raisonnement absent reste inconnu. Séparer temps mesuré
du transport simulé, coûts synthétiques et résultats expérimentaux.
Réserver le correcteur à une étape hors transport. Conserver les
dénominateurs et les statuts, y compris les demandes non envoyées.

## Interface livrée

Le contrat Python Provider sépare préparation, envoi et décodage. La CLI
instancie exclusivement Fixture. Les octets JSON suivent le sous-ensemble
texte de Responses. Le simulateur est en mémoire, sans HTTP, SDK, réseau,
clé ou compte fournisseur. Les options store=false, tools=[], tool_choice
none et truncation disabled sont vérifiées dans les demandes synthétiques.
Les messages restent ceux du plan manuel. Un changement de version de
l'API, d'identité du modèle ou de politique de stockage devra être vérifié
sur le service réel. Aucun fournisseur externe qualifié.

Le journal SQLite local conserve les requêtes et réponses brutes, les
empreintes et la durée du transport en nanosecondes. Utiliser un dossier
privé distinct par campagne. Le mode start exige un dossier neuf. Une
transaction immédiate vérifie le préfixe et réserve le prochain numéro
avant le transport. Le reçu brut est validé après persistance. Une seconde
exécution concurrente ne doit jamais pouvoir renvoyer le même numéro.
En cas de timeout ou de doute, garder le journal et rapprocher la demande
de la facturation avant toute décision humaine. Ne pas effacer une
réservation. Un autre dossier constitue une autre campagne, sans plafond
commun. Les empreintes détectent des altérations accidentelles, sans
garantie contre un éditeur capable de recalculer les empreintes.

L'estimation avant envoi est une borne sur le profil configuré. Le plafond
ne vaut que si les bornes, le tarif et la tarification du fournisseur sont
effectivement garantis. Un contrôle après envoi ne pourrait pas annuler
une dépense. Avant toute activation réelle, vérifier la borne d'entrée
incluant les surcoûts du protocole, la limite de génération, les tarifs
datés par modèle et niveau de service, les paliers, le cache, les frais
annexes, les délais et l'absence de renvoi automatique. Les taxes, le
change, le coût de préparation RTLPrep et le forfait ChatGPT sont exclus.
Ne jamais déposer de secret ou de journal de campagne réel dans Git.

## Reproduction locale

Depuis la racine du dépôt, BASE désigne le paquet public 7K vérifié
avec conditions et oracle. Le dossier RUN ne doit pas encore exister.
Les compteurs et durées proviennent du simulateur uniquement.

```sh
RUN=$(mktemp -d)/campagne
python -m scripts.rq3_api "$BASE/conditions" estimate --budget-nusd 70000000
python -m scripts.rq3_api "$BASE/conditions" start --campaign "$RUN" --budget-nusd 70000000 --limit 7
python -m scripts.rq3_api "$BASE/conditions" resume --campaign "$RUN" --budget-nusd 70000000
python -m scripts.rq3_api "$BASE/conditions" audit --campaign "$RUN" --budget-nusd 70000000
python -m scripts.audit_rq3_api "$BASE/conditions" "$BASE/oracle" "$RUN" --budget-nusd 70000000
python -m pytest -q tests/test_rq3_api.py
```

## Résultats du contrôle après gel 3306102

48 requêtes distinctes et 48 reçus uniques. Les sept premiers reçus
restent identiques après reprise de 41 demandes. Relecture sans envoi et
recompte séparé de SQLite contre la page 7M. Plafonds 6 143 999 et
7 394 000 vérifiés avec respectivement zéro et deux appels simulés.

| Compteur synthétique | Par bras de 16 | Total |
|---|---:|---:|
| Entrée | 16 000 | 48 000 |
| Dont cache | 3 200 | 9 600 |
| Sortie | 1 600 | 4 800 |
| Dont raisonnement | 640 | 1 920 |
| Coût fictif en nUSD | 20 000 000 | 60 000 000 |

Les 48 textes factices sont volontairement hors schéma 7D. Ce contrôle
vérifie la conservation des statuts dans le correcteur. Aucun score de
modèle ne peut en être déduit. Les tests incluent accès concurrents,
interruption après réservation, dérive de profil, altération du journal,
usage absent, cache impossible, refus, doublon et troncature.
