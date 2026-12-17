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
