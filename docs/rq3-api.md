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
