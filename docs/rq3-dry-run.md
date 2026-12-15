# 7F — Répétition hors ligne du pilote public

## Contrat préalable

Axes H, I et K. Dettes FUT-AGENT-01 et PR16-BENCH-01. Base #422.
Hypothèse à vérifier avant toute inférence : on peut présenter une question
à la fois, conserver les 48 cases du plan 7D et détecter une erreur de
distribution ou de reprise sans donner l'oracle au participant.

Le contrôleur de confiance utilise exclusivement les 44 fichiers publics
de #416 et la consigne de #421. Il en vérifie les empreintes avant tout
essai. Un bloc suit l'une des six permutations de A, B et C. Les six blocs
de répétition traversent chaque permutation une fois, sans créer six unités
statistiques indépendantes. Les quatre variantes corrélées de développement
sont exclues de l'évaluation finale. Aucun accès à la réserve 7E.

Pour chaque variante et chaque question, les trois paquets contiennent la
même consigne, le même texte de question et le même RTL. B ajoute l'index.
C ajoute à B les réponses structurées de deux serveurs MCP en lecture seule,
pour les six affectations et les deux extrémités annoncées, indépendamment
de la question. Aucun instantané brut, chemin, autre question, identifiant de
réponse, historique ou résultat de simulation dans l'entrée. Le contrôleur
acquiert ces réponses une fois par variante, en mode statique. La navigation
interactive et la stratégie de choix d'outils ne sont pas évaluées.

Une sonde fixe, sans modèle, renvoie uniquement l'empreinte de son entrée.
Une nouvelle exécution isolée est requise par case. Critères avant succès :
ouverture de fichier et création de socket refusées avant traitement de la
requête, empreinte exacte, un seul journal par bloc, mêmes bornes par bras,
reprise sans répéter une case terminée et refus d'une entrée modifiée.
Le contrôle négatif de bout en bout doit donner 48 réponses hors schéma
au sens de 7D et zéro succès conjoint. Tout incident reste compté.

Mesurer les octets réellement transmis à la sonde, la durée des processus
et le coût d'acquisition des réponses. Distinguer acquisition initiale,
réutilisation et reconstruction. Laisser inconnus les tokens, prix et
latences d'un modèle. La validation porte sur cette sonde seulement.

## Reproduction

Utiliser Python 3.11, les dépendances épinglées du projet et Linux avec
libseccomp.so.2. Les étapes de construction peuvent être remplacées par les
dossiers publics 7A et 7B déjà vérifiés. Utiliser un répertoire de travail
privé hors dépôt. Les commandes ci-dessous partent de la racine du dépôt.

```sh
set -eu
work=$(mktemp -d)
python -m scripts.check_rq_native_conditions "$work/inputs"
python -m scripts.check_rq_native_pilot "$work/reference"
for i in 0 1 2 3 4 5; do
  python -m scripts.run_rq3_dry "$work/inputs" "$work/block-$i" --block "$i"
  python -m scripts.audit_rq3_dry "$work/inputs" "$work/block-$i" --block "$i"
  python -m scripts.score_rq3_pilot "$work/reference" "$work/block-$i/journal.json" > "$work/scores-$i.json"
done
```

Le contrôleur exécute les serveurs de confiance. La sonde fixe démarre
avec Python isolé, sans site, environnement hérité ni descripteurs de données
autres que les flux standard. Avant lecture sur l'entrée standard, un filtre
seccomp autorise uniquement les opérations nécessaires sur les flux, la
mémoire et la fin du processus. La sonde vérifie le refus de l'ouverture
du témoin et de la création d'une socket. L'absence de filtre fonctionnel
provoque un échec. Aucun code choisi par le participant n'est accepté.
La création d'espaces de noms par Bubblewrap a été refusée dans le Cloud.
L'isolation mise en œuvre s'applique à la sonde après son initialisation.
Elle ne protège pas contre un interpréteur ou un contrôleur compromis et
n'autorise pas de déduire qu'un client LLM externe serait isolé.

Une entrée est le JSON compact à clés triées de la consigne, du RTL et du
texte de la question, avec index pour B/C et trois réponses MCP pour C.
Les caractères non ASCII sont échappés. Plafond par défaut de 16 384 octets
et délai de 5 secondes par sonde. Les serveurs disposent d'un délai distinct
de 45 secondes par variante. Le contrôle 7C reste actif. Un échec pendant
la préparation invalide le bloc avant l'envoi aux sondes.

Le fichier run.json lie le plan aux entrées, aux limites, à Python et aux
scripts du contrôleur et de la sonde. Après chaque case, le journal est
remplacé atomiquement. Relancer la même commande vers le même répertoire
reconstruit et contrôle les entrées, comptabilise cette nouvelle acquisition
et reprend après la dernière case enregistrée. Une interruption entre envoi
et sauvegarde peut répéter la sonde en cours. Ce mécanisme reste réservé à
la répétition sans facturation. Une case échouée enregistrée est conservée.
Un échec de transport, de contrôle ou de budget donne un code de sortie
non nul. Le journal 7D est exporté à la fin des 48 cases. Le hachage du
fichier de reprise détecte une corruption accidentelle, sans signature
contre une réécriture volontaire. L'audit reconstitue indépendamment les
paquets d'un bloc complet à partir des instantanés de référence et vérifie
chaque reçu, sans faire appel au contrôleur ni aux serveurs.

## Résultats locaux sur les fichiers figés

Les six ordres ABC, ACB, BAC, BCA, CAB et CBA donnent les mêmes volumes
par bras. Les 288 reçus ont été vérifiés. Le correcteur 7D classe chaque
reçu de transport comme invalid_schema, avec zéro succès conjoint. Ce test
négatif confirme qu'un reçu ne se confond pas avec une réponse matérielle.

| Entrée de la sonde | Octets confirmés sur 16 cases par bloc |
|---|---:|
| A, RTL et texte commun | 30 492 |
| B, avec index | 49 740 |
| C, avec index et réponses MCP préchargées | 106 940 |

La livraison systématique en C coûte environ 3,51 fois le volume de A
sur ce pilote. Ces octets incluent les répétitions de métadonnées et
l'échappement JSON. Ils excluent l'enveloppe d'un fournisseur, les
descriptions d'outils interactifs et le transport serveur. Ne pas convertir
ce rapport en gain ou perte de tokens ni en estimation du prix d'un modèle.

Une reconstruction séparée des 44 fichiers 7B, avec ses contrôles MCP,
a pris 5,92 s dans le Cloud. Les fichiers sont identiques octet par octet.
L'acquisition contrôlée des 12 réponses par bloc, démarrage des serveurs
et audit inclus, a pris entre 5,01 et 5,52 s. Les réponses sont réutilisées
sur les quatre questions de chaque variante. Médiane des 288 durées de
sonde, démarrage inclus, 14,83 ms. Mesures locales sans garantie de cache
froid. Les durées de préparation et de reconstruction se recouvrent en
partie et ne doivent pas être additionnées pour chiffrer un essai.

Restent à qualifier avant inférence le canal de modèle, sa révision,
l'isolation effective des comptes et des caches, le comptage réel, les
budgets et l'autorisation distincte. Prévoir des contrôles spécifiques
pour l'agent interactif et pour ses appels d'outils. Aucune opération
sur le corpus réservé n'est nécessaire pour développer ces contrôles.
