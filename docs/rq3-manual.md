# 7M — Sonde CLI et pilote manuel public

Base [#429](rq3-portable.md). Contrat avant collecte manuelle.
Aucune génération, dépense API ou ouverture de la réserve 7E.

## Portée

Observer les noms des outils proposés par Codex à un fournisseur factice
local sur une demande synthétique. Un outil restant suffit à refuser le
critère strict zéro outil. Une liste vide ne qualifierait pas à elle seule
l'isolation, les messages ajoutés ou le service ChatGPT réel.

Préparer les 16 triplets A/B/C de 7K, une conversation temporaire neuve
par message. A expose le RTL, B sa représentation, C les deux. D exige
un vrai canal MCP et reste hors de ce pilote manuel. Adopter trois
passages de 16 questions, chaque exercice une fois par passage, avec
rotation des bras sur les trois passages. Consigner le premier essai,
les refus, troncatures, erreurs et absences. Aucun remplacement.
Le modèle affiché doit rester identique sur un journal. La version servie,
l'historique, les budgets, outils, temps d'inférence et coûts restent
invérifiables sur cette voie. Aucune qualification pour l'aveugle.

Correction séparée avec le correcteur 7D et les références épinglées.
Critère conjoint sur 16 essais prévus par bras, composantes séparées et
statuts conservés. Une réponse invalide ne doit pas être réparée.
La page opérateur ne contient ni référence de notation ni réponse attendue.
Aucune performance modèle ne sera inférée des contrôles synthétiques.

## Mesure native hors inférence

Codex CLI 0.172.0-alpha.2 avec répertoire de travail vide et dossier
Codex temporaire, environnement sans identifiants hérités, session
éphémère en lecture seule. La sonde locale reçoit une requête Responses
sur 127.0.0.1 pour un marqueur synthétique, observe uniquement les noms
des outils et les rôles puis renvoie volontairement HTTP 400. La sortie
non nulle du client seule n'est jamais un résultat concluant. La sonde
exige une requête témoin reconnue. Elle ne sert aucune génération.

| Profil | Outils annoncés |
|---|---|
| Recherche web, shell, exécution unifiée, agents, apps, plugins et suggestions désactivés | create_goal, get_goal, request_user_input, update_goal, view_image |
| Même profil, objectifs, affichage et génération d'images, veille également désactivés | request_user_input |

Deux passages du script concordants. Deux messages de rôle développeur
et deux de rôle utilisateur dans les deux profils. Le mode strict sans
outil est refusé pour ces profils. L'annonce d'un outil ne démontre ni
son exécution ni l'accès aux fichiers. Le service authentifié et ses
outils restent à vérifier séparément. Ne pas généraliser à toute la CLI.

## Utilisation de la page opérateur

1. Ouvrir la page HTML dans un navigateur local. Saisir le nom affiché
   du modèle. Choisir une conversation temporaire vierge, sans outils,
   instructions personnalisées ni fichiers. Si ces conditions sont
   impossibles à respecter, arrêter et consigner la difficulté.
2. Copier uniquement le message courant. Ne pas envoyer la page, le
   journal, le ZIP, les résultats ni les autres messages. Une conversation
   différente pour chaque exercice, sans reformulation ni relance.
3. Coller la première réponse intégrale dans la page, y compris les
   éventuelles balises Markdown. Choisir le statut approprié. Conserver
   le préfixe en cas de troncature. Une réponse complète mais incorrecte
   ou mal formée reste une réponse. Valider chaque essai une seule fois.
4. Télécharger régulièrement le journal JSON. La page conserve les données
   en mémoire seulement. Pour reprendre, charger le dernier journal dans
   une page vierge. Un préfixe incomplet peut être évalué. Un exercice
   absent reste dans le dénominateur. Le mécanisme vérifie l'ordre et les
   identifiants des messages, sans authentifier les réponses ou leur auteur.
5. Pour une correction différée, transmettre le journal à l'évaluateur.
   Le contrôle hors ligne refuse les entrées en double ou permutées.
   Les scores sont exploratoires. Les messages ne portent pas de nom
   de bras mais leur contenu rend leur nature perceptible.

Les fichiers texte numérotés de 01 à 48 contiennent les mêmes messages
que la page. En l'absence de navigateur compatible, conserver séparément
pour chaque numéro le nom du modèle, la réponse brute et le statut.
La page HTML reste le moyen prévu pour produire le journal automatiquement.

## Reproduction du côté évaluateur

OLD désigne le paquet 7K vérifié. Le script de sonde est optionnel et
nécessite la version de CLI indiquée. La génération des messages et la
correction ne nécessitent aucune connexion à un modèle.

```sh
python -m scripts.rq3_cli_witness
python -m scripts.rq3_manual "$OLD/conditions" --page > RTLPrep-7M.html
python -m scripts.rq3_manual "$OLD/conditions" --text exercices
python -m scripts.rq3_manual "$OLD/conditions" --score "$OLD/oracle" journal.json > scores.json
```

Le plan fixe les clés de cas triées. Pour le passage b et le rang i
indexés à partir de zéro, le bras est ABC[(b+i) modulo 3]. Le journal
requiert un libellé de modèle, un statut et le texte brut par entrée.
L'identifiant est le SHA-256 du JSON canonique sans saut final.
Aucun nettoyage du texte avant correction. Les décisions de 7D restent
inchangées. Ce pilote n'est pas randomisé. La répétition des cas, la
saisie humaine et le contexte non vérifié limitent toute comparaison.

## Vérifications locales

Les 48 messages ont été rapprochés des paquets 7K et des exports texte.
La reprise de 16 sorties historiques A de 7G retrouve les sept nombres
de succès d'origine. B et C ont été marqués en erreur technique dans ce
contrôle synthétique. Aucun résultat expérimental nouveau.
Chromium Cloud a bloqué la navigation directe file://. Essai hors réseau
sur le contenu HTML chargé en mémoire à largeur 375 px. Saisie, refus de
réponse vide, téléchargement, refus d'identifiant altéré, reprise et fin
de 48 essais factices vérifiés. Le journal de contrôle conserve une sortie
JSON invalide et 47 refus synthétiques. Le fonctionnement du presse-papiers
et les conversations ChatGPT réelles restent à qualifier.
