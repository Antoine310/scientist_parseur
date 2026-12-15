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
