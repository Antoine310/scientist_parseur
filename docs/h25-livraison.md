# H25 · Conservation jusqu’au message

Point de départ [#570 certifiée](https://github.com/Antoine310/scientist_parseur/pull/570#issuecomment-7876900152)
à `f45d28cf2c500681161b79e310d6fbe4ab44d098`. Une information
reconstructible hors ligne peut encore disparaître dans la sélection,
la pagination ou le message fourni à un agent.

## Contrat préalable

Évaluer une sélection progressive explicite. Découvrir les clés, limiter
une requête à une instance ou un fichier, puis à une occurrence. Une
sélection différente doit rester accessible par une autre requête.
Distinguer ce qui est livré dès le premier message, ce qui requiert
une suite et ce qui est hors de la vue. Conserver l’identité de la
configuration, la provenance, la portée et les refus avec leur raison.
L’absence de résultat dans une sélection ne prouve aucune absence RTL.

| Étape | Sélection | Témoin externe au serveur |
|---|---|---|
| A · sites | Quatre familles H24b, instance et slot, filtre négatif | Inventaire H21, reçus de conversion des archives, défaut de la projection H23 |
| B · texte | Fichier, positions et lignes à la demande | Jetons physiques de H24, dont les positions complémentaires H23c |
| C · écritures | Écriture dans son processus avec gardes, alternatives et actions | Parcours natif H24b, dissocier syntaxe et effet |

Figer chaque correcteur avant la production. Égalité par clé et par
champ sur les deux configurations de développement. Rejeter omission,
ajout, duplication, mélange de configurations, modification et suite
incomplète. Le serveur expérimental en lecture seule reçoit une vue
préparée hors ligne et épinglée. Les témoins et le RTL sont réservés au
correcteur. Tester le SDK MCP réel sur stdio et lire exclusivement le
texte effectivement remis au client. Mesurer séparément le résultat MCP
resérialisé et le message outil canonique du client de référence, avec
un plafond par message de 4 096 octets, enveloppe incluse. Tester aussi
des budgets insuffisants. Aucun débit, coût en tokens ou comportement de
fournisseur ne se déduit de ces octets.

### A · Critères

Réconcilier les 121 872 visites H24b par configuration, instance et slot.
Mesurer séparément les 874 résultats négatifs et les 435 absents des
seuls compléments H23. Vérifier le détail des conversions lorsque le
reçu existe. Un lien syntaxique n’autorise jamais à supprimer le statut
historique ni à conclure à une exécution. Ne pas modifier le résultat
négatif H24b. Les autres familles restent hors de cette sélection.

### Limites durables

Conserver [H21](h21-conservation.md), [H22–23](h22-h23.md) et
[H24](h24-autonomie.md), notamment les 5 509 visites hors famille,
les 298 ascendances, les trois divergences et les deux refus du traceur.
Aucune extrapolation à tout SystemVerilog, aux configurations non
élaborées ou à la fidélité temporelle. Le choix automatique du meilleur
contexte selon la question reste une hypothèse O9. Aucune inférence.

La vérification initiale du témoin a trouvé des reçus de positions
au-delà des conversions. Inclure également les reçus de sélection
élémentaire et d’intervalle. La connexion conserve son statut sans
reçu de position. Les clés des 24 et 404 instances concernées et leurs
réponses attendues ont été figées avant le service.

| Configuration | SHA-256 canonique des groupes attendus |
|---|---|
| CV32E40P | `5090367c256913c820fa4f3f27f910359e516ed20d375f55598c55218d50abe9` |
| CVA6 RV64 | `7034b8629f1ef0ba08f013b15d59979c9f00a11dd141041811d01474530f90d1` |
