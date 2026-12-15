# 7E — Réserve expérimentale hors dépôt

## Contrat préalable

Axes G, I et K, dettes FUT-AGENT-01 et PR16-BENCH-01. Base #421.
Le pilote 7A–D est public et exclu. Hypothèse testable avant inférence :
une réserve distincte de petits circuits séquentiels peut être vérifiée hors
du moteur, puis identifiée sans publier les questions, RTL ou réponses.

Première strate proposée, huit familles de conception distinctes, une
configuration chacune. Une famille constitue un bloc pour les comparaisons.
Les quatre questions par bloc sont corrélées. Deux portent sur une transition,
une sur deux transitions et une impose l'abstention. L'état initial du dernier
cas est inconnu. Deux historiques légaux conduisant à des valeurs différentes
sont requis. L'ordre des questions et les stimuli sont figés avant évaluation.
Les variantes ne sont pas choisies selon la capacité de réponse de RTLPrep.

Le périmètre v1 est un registre de quatre bits observé après chaque front
montant, avec chargement synchrone initial d'un état connu. Pour tous les
16 états, les deux commandes binaires et les 16 données, vérifier le chargement
puis la transition normale. L'oracle mathématique est écrit séparément du RTL.
Comparer les 1 024 transitions par famille à Verilator 5.040 et à un deuxième
simulateur. Le second contrôle partage le banc et ne remplace pas l'oracle.
Exclure X/Z, collisions entre processus et assertions de portée CPU.

Figer avant simulation les stimuli, la table de référence, les réponses, les
lignes de support et les témoins. Refuser toute divergence, ligne inexistante,
doublon de contenu exact ou modification après gel. Un reçu public doit
permettre une nouvelle vérification sans publier un hachage par réponse.
Conserver les sources et programmes de reproduction dans le paquet privé.
Toute tentative échouée reste documentée. Ne pas modifier les oracles 7D.

Critères à réserver pour la notation ultérieure : exactitude de la valeur
terminale ou abstention, valeurs intermédiaires lorsqu'elles sont déterminées,
support complet et citations surnuméraires comptés séparément. Pour une
abstention, accepter toute paire d'états légaux donnant deux sorties distinctes,
sans exiger la paire choisie par l'évaluateur. Les explications libres restent
hors score automatique. Mesurer les absences et échecs par bras.

## Reçu v1 et reproduction

Le [reçu](../benchmarks/rq3-reserve-v1.json) engage les 31 fichiers du
répertoire privé reserve. Le manifeste interne est une liste triée par
chemin POSIX de paires [chemin, SHA-256 hexadécimal des octets], sérialisée
en JSON compact ASCII sans saut de ligne. Seule l'empreinte globale et les
effectifs sont publiés. Un aléa privé de 32 octets est inclus. L'empreinte
lie le contenu et ne chiffre ni les fichiers ni leurs copies.

Depuis la racine du dépôt, sur un répertoire externe de confiance en lecture
seule, lancer `python -m scripts.verify_rq3_reserve "$RESERVE"`.
Le vérificateur lit uniquement les fichiers attendus, sans exécuter leur code.
Il contrôle leur identité, les dénominateurs, les traces, les témoins et
les tables des deux simulateurs. Une divergence entraîne un refus. Le
vérificateur ne démontre ni l'authenticité d'une simulation ni la pertinence
sémantique d'une citation par le seul contrôle de ses bornes. La CI travaille
sur une fixture publique fictive et des mutations. Ne jamais déposer le
paquet privé dans Git, une archive Actions ou un dossier accessible aux agents.

Pour un rejeu autorisé après contrôle du reçu et revue privée des programmes,
copier la réserve vers un environnement isolé avec les outils épinglés.
Depuis cette copie, lancer `python -B replay.py "$NOUVEAU_RAPPORT"` vers un
chemin neuf externe, puis comparer les tableaux results avec simulations.json.
Le programme demande explicitement la version Verilator 5.040. Icarus est
issu d'OSS CAD Suite 2026-11-18, version affichée 14.0 devel
(s20260301-1164-g0b15315c1-dirty). Garder les versions et les éventuels
écarts, sans mettre à jour automatiquement le reçu.

## Résultat et limites

Les deux simulateurs reproduisent chacun 8 192 chargements contrôlés et
8 192 transitions normales. Ce sont les mêmes 8 192 transitions comparées
deux fois. Le contrôle complémentaire a reconstruit les adresses de table
par concaténation binaire et parcouru les séquences depuis les 16 états
possibles. Il a retrouvé les 24 traces déterminées et les huit paires de
témoins, et confronté les supports aux lignes physiques suivant la règle
structurelle du paquet. Le contrôle des fichiers RTL n'a trouvé aucune
égalité exacte avec un objet Git des références locales examinées. Ces
tests ne détectent pas toutes les équivalences sémantiques ni les fuites.

La réserve est séparée du code de développement. Son auteur connaît les
générateurs et les références. Exclure les sessions exposées, garder les
oracles privés et faire revoir le gel indépendamment avant toute campagne
finale. Les huit familles partagent une interface et un banc. Elles ne
constituent pas huit architectures CPU ni une justification de puissance
statistique. L'indépendance des unités, les profils CPU et IP réservés,
l'analyse de puissance et les ablations de I2 restent à établir.

Pour 7F, tester l'isolation sur des données de développement disjointes.
Le contrôleur de confiance devra distribuer seulement la consigne, le RTL
et la question du cas courant, avec la même information commune par bras.
Ne pas transmettre le répertoire complet, les autres questions ou les
artefacts d'évaluation. Distinguer une consultation indisponible d'une
réponse incorrecte. Ne pas adapter le moteur sur ces cas réservés. Le
correcteur 7D reste limité au pilote public et ne doit pas servir directement
à noter le nouveau schéma.
