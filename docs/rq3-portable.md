# 7L — Transport portable et contrôle de l'isolement

Base [#428](rq3-agent-isolation.md). Contrat avant implémentation.
Aucun appel de génération ni accès à 7E. L'objectif est de tester la
séparation entre contrôleur, participant et correcteur sur le pilote
public. La qualification d'un fournisseur reste une décision distincte.

## Observation Codex Cloud

CLI 0.172.0-alpha.2. Le statut signale une connexion ChatGPT. L'aide
annonce le choix du modèle, la session éphémère, le schéma de sortie et
les événements JSON. Le schéma app-server expose une notification
d'usage par tour. Aucun compteur de génération ni coût mesuré.
Deux essais avec codex sandbox, lecture seule et profil explicite de
lecture restreinte sans réseau avec configuration gérée, échouent à
la construction de la commande Bubblewrap. Le diagnostic demande un
répertoire de socket app-server appartenant à l'utilisateur en mode
0700. Les répertoires temporaires privés n'ont pas résolu le problème.
Un test direct de Bubblewrap refuse la création d'espace de noms.
Aucun témoin lu par ces commandes, aucune conclusion de confidentialité
possible. Ni modification des protections ni lancement de codex exec.
Les permissions du shell seules ne qualifient pas les autres outils,
le contexte et le réseau de l'agent.

## Critères de la répétition publique

- Reconstituer les quatre bras 7K depuis leurs entrées épinglées.
  Ne transmettre qu'un message canonique par processus. Le contrôleur
  garde les identifiants, autres bras et références de notation.
- Protocole JSON par ligne. A, B et C refusent tout outil. D admet les
  trois appels exacts de son manifeste, chacun une fois au maximum,
  uniquement dans la variante courante. Vérifier les réponses avec les
  serveurs MCP et distinguer leur acquisition de leur restitution.
- Rejouer les 64 cas avec un témoin fixe sans modèle. Avant lecture du
  message, contrôler le refus d'ouverture de fichiers et de création
  de socket. Tester aussi des requêtes interdites, la substitution
  de paramètres, les reçus incohérents et les interruptions.
- Refuser la validation globale dès qu'une case manque ou diverge.
  Les statuts de transport ne sont jamais des réponses RTL. Aucun score,
  gain, prix, appel GPT ni admissibilité du canal partagé déduits.

## Résultats après gel d6d0dfd

Le mode export reconstruit le rapport public 7K dans le contrôleur,
vérifie son SHA-256 et écrit une seule ligne JSON sans identifiant de cas
ni autres questions. Le rapport complet doit rester côté évaluateur.
La répétition Linux lance un processus fixe par message avec environnement
vide, répertoire temporaire, Python isolé, descripteurs auxiliaires
fermés et délai de 10 s. Deux fichiers synthétiques lisibles par le
parent sont placés dans le répertoire du témoin et son parent.
Le témoin charge du code de confiance avant le filtre seccomp de 7F.
Il exige ensuite EPERM pour les deux ouvertures et la création d'une
socket avant de lire l'entrée. Le contrôleur vérifie les empreintes des
octets transmis et le code de sortie. Aucun code participant chargé.

| Contrôle | Résultat local |
|---|---:|
| Messages et reçus concordants | 64/64 |
| Refus de lecture exigés par le témoin | 128 |
| Refus de création de socket exigés | 64 |
| Appels MCP réels du contrôleur par passage | 12 |
| Restitutions D depuis le cache | 48 |
| Octets des messages hors délimiteurs | 166 368 |
| Octets des réponses MCP restituées | 57 024 |

La première répétition et celle après fermeture explicite des sessions
interrompues produisent le même rapport. Les nombres du tableau sont
par passage. Audit par reconstruction depuis le rapport 7K et les
instantanés publics, avec contrôle de la population, des requêtes,
des réponses et de leurs tailles. Les reçus déterministes vérifient la
correspondance des contenus. Ils ne constituent pas une attestation
cryptographique d'exécution ou de fraîcheur.

## Interface et refus

Le transport échange du JSON compact ASCII à clés triées, avec un saut
de ligne LF et une limite de 65 536 octets par trame, LF inclus.
La première trame est le message. Une demande contient uniquement
la clé `call` avec une entrée exacte de `allowed_calls`. Le contrôleur
associe les trois requêtes D aux réponses reconstruites et contrôlées
dans la variante courante. Il ne transmet aucun paramètre libre aux
serveurs. Le témoin fixe les parcourt dans l'ordre annoncé puis rend
`witness` et `replies`, SHA-256 du message et liste des SHA-256 des
réponses hors LF. Un reçu anticipé, une répétition ou une trame imprévue
ferment la session en échec. Les tests incluent les substitutions
booléen/entier, les réponses permutées et les interruptions.

Le mode export et le vérificateur de rapport sont indépendants du
fournisseur. La sonde native nécessite Linux et libseccomp. Pour reproduire,
prendre OLD comme dossier décompressé de 7K et exécuter depuis le dépôt.

```sh
python -m scripts.rq3_handoff "$OLD/conditions" --export w8-1-B D > one.json
python -m scripts.rq3_handoff "$OLD/conditions" --rehearse > transport.json
python -m scripts.audit_rq3_handoff "$OLD/conditions" "$OLD/packets.json" transport.json
python -m pytest -q tests/test_rq3_handoff.py
```

SHA-256 de transport.json incluant le LF final
`fc74fc123322aeae250efa187833f0db4d9d55dfa0da2b5c82e470fee002e793`.

## Limite et étape suivante

L'isolation mesurée vaut uniquement pour cette sonde après initialisation.
Elle interdit aussi les appels réseau nécessaires à une CLI hébergée.
Un export dans un fichier ne suffit pas à isoler un agent ayant accès au
dépôt. Le bras D teste un cache déterministe, sans décision autonome.
Pour une campagne GPT, placer un adaptateur de confiance hors de l'espace
du participant. Il devra ouvrir une session sans historique, transmettre
le seul message, contrôler les outils et le réseau, vérifier identité,
budgets et compteurs puis remettre la réponse brute au correcteur séparé.
Exiger de nouveaux tests de confinement sur ce canal réel. Ne pas étendre
les résultats à Codex, à un modèle externe ou à la réserve 7E.
