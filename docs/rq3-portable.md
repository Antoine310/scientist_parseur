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
