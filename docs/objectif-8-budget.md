# Q5 — Consultation progressive sous plafond cumulé

## Contrat et expérience avant implémentation

Reprendre les 4 890 ports des deux instantanés v3, y compris les refus.
Un parcours par port et par instance en aval, profondeur quatre, conditions
actives, présentation auto, au plus sept préfixes par page. Témoin #444
intégral avec son empreinte et ses coûts de réponses inchangés. Ajouter
au témoin le JSON canonique des arguments de chaque appel explicite.
Comparer deux plafonds indépendants de 2 048 et 8 192 tokens par parcours.
Même ordre des préfixes. Réduire la dernière page si nécessaire sans retirer
de champ à un chemin. Autoriser l'arrêt du consultant entre deux appels.

Compter séparément chaque objet d'arguments et chaque réponse structurée
en JSON canonique avec cl100k_base historique hors ligne. Inclure tous
les curseurs, les reprises et les refus pour budget insuffisant. Exclure
l'enveloppe RPC, les définitions des outils, le transport CLI, les messages
du modèle, les appels mal formés et la construction du graphe. Ce plafond
local n'est pas une limite de facturation. Aucun appel de modèle.

Valider le cumul indépendamment du serveur, la continuité sans répétition,
la récupération exacte des préfixes retournés et de leurs faits, l'arrêt
et les limites, le rejet des curseurs périmés et la parité CLI/MCP.
Rapporter les coûts et le nombre de consultations complètes, partielles
et sans préfixe, les refus structurels et le nombre de chemins de deux
à quatre ports récupérés sur les 7 119 de #442. Séparer les comparaisons
à contenu complet des parcours incomplets. Ne jamais présenter la perte
d'information comme une économie à qualité égale. Préserver les surcoûts.

## Interface

Dépendance optionnelle tiktoken 0.12.0. Passer le paquet js-tiktoken
1.0.21 déjà épinglé à --ranks. Le chargeur hors ligne historique a été
déplacé dans rtlprep.offline_tokens avec les mêmes empreintes SHA-512
et SHA-256. Sans paquet, le serveur conserve ses outils habituels.
Utiliser les instantanés v3 de rtlprep-rq-nba-decisions certifiés.

```sh
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --ranks "$RANKS" --budget-paths pc_o --kind port --instance cv32e40p_core.if_stage_i.aligner_i --tokens 2048
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --ranks "$RANKS" --stdio
```

En MCP, appeler rtl_path_budget avec les arguments suivants.

```json
{"request":{"name":"pc_o","kind":"port","instance":"cv32e40p_core.if_stage_i.aligner_i","tokens":2048}}
```

Si stop vaut more, réutiliser exclusivement le nombre resume reçu,
par exemple `{"request":{"resume":1}}`. Un curseur est à usage unique.
Une seule consultation active par serveur stdio. Une nouvelle consultation
remplace la précédente. Aucun stockage intersession. En Python, PathBudget
reçoit PortPaths et l'encodeur épinglé. rollout émet les réponses à la
demande. La CLI déroule automatiquement la consultation en JSON par ligne.

Le plafond porte sur chaque parcours valide, de 128 à 1 000 000 tokens.
Les deux objets JSON de chaque échange sont comptés séparément. La page
détaillée conserve ses conditions et utilise la sélection auto de Q4.
Le serveur essaie sept préfixes puis réduit la page si nécessaire.
Avant de proposer une reprise, il réserve au minimum les arguments du
curseur et un refus. Le champ stop externe prévaut sur next_offset.
Seul end termine l'énumération à la profondeur demandée. budget peut
livrer une dernière page partielle ou un refus sans page. truncated
signale la limite du graphe. Consulter aussi le statut interne de la page.
Une exclusion peut être intégralement restituée sans chemin exploitable.
Un budget incapable de financer même la demande et son refus est une erreur
de protocole hors mesure. Les erreurs, reprises invalides et redémarrages
ne sont pas couverts par ce plafond. Il ne limite pas la consommation CPU.

## Résultats sur le corpus figé

| Budget par départ | Appels | Arguments | Réponses | Complètes | Partielles | Sans préfixe | Chemins récupérés |
|---|---:|---:|---:|---:|---:|---:|---:|
| Témoin #444 | 5 309 | 365 929 | 5 350 995 | 4 890 | 0 | 0 | 7 119 |
| 2 048 | 5 159 | 300 102 | 4 190 855 | 4 606 | 284 | 0 | 4 689 |
| 8 192 | 5 220 | 300 529 | 4 911 136 | 4 848 | 42 | 0 | 6 229 |

269 et 42 réponses finales de refus sans page respectivement, après
livraison d'au moins un préfixe. Les 965 exclusions structurelles sont
restituées à chaque plafond. Les 4 890 points de départ seuls ne figurent
pas dans les 7 119 chemins. Au plafond bas, CV32E40P restitue 1 182/2 193
chemins et CVA6 3 507/4 926. Au plafond haut, les résultats passent à
1 594/2 193 et 4 635/4 926. Ces comptages mesurent la conservation des
chemins qualifiés disponibles, aucune couverture globale du RTL.

Pour les seules consultations complètes à 2 048, le coût des arguments
et réponses passe de 3 980 468 à 3 966 650 tokens. À 8 192, il passe de
4 906 849 à 4 884 101. Ces sous-populations sont différentes. Les écarts
de 0,35 % et 0,46 % concernent les arguments explicites du protocole.

### Sensibilité exploratoire ajoutée après le premier résultat

Recompter les mêmes échanges complets en omettant les paramètres par
défaut des deux interfaces, sans changer les réponses ni rejouer une
nouvelle politique de choix des pages. À 2 048, le témoin passe à
3 920 590 et le progressif à 3 925 196, soit un token supplémentaire
pour chacune des 4 606 consultations. À 8 192, le témoin passe à
4 842 034 et le progressif à 4 840 469. Le gain agrégé de 1 565 tokens
masque 4 694 surcoûts et 154 gains. La conclusion sur le coût est sensible
au protocole. Aucun avantage général à contenu égal n'est établi.

L'archive rtlprep-rq-path-budget contient un rapport par cœur. Chaque
entrée samples donne instance, slot, nombre de préfixes incluant le départ,
appels témoins, appels à 2 048 et appels à 8 192. Un appel témoin donne
tokens des arguments, tokens de la réponse auto, octets et tokens de la
réponse standard. Un appel progressif donne tokens des arguments, tokens
de la réponse, nombre de préfixes retournés et arrêt. Chaque parcours
mesuré démarre dans une session indépendante. Les compteurs absents
valent zéro. Les empreintes #444 et les conditions des chemins sont
contrôlées sur le même corpus de développement.
