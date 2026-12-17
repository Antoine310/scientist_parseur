# O8-E · Mutualisation des réponses

## Contrat figé avant mesure

Rejouer les 12 questions Q6 sur CV32E40P et CVA6 RV64 dans les trois
modes D4 (intégral, 2048 et 8192 avant compléments). Garder toutes les
requêtes et réponses des sondages D4, y compris les refus. Vérifier leurs
empreintes, leurs coûts et l'ordre. Ne jamais mutualiser entre questions,
architectures ou budgets.

1. E1 · Dénombrer les occurrences de faits par instance et slot après
   expansion, distinguer répétition exacte et variantes. Intersecter chemins
   et réponses terminales, sans attribuer une équivalence fonctionnelle.
2. E2 · Mutualiser des sous-arbres JSON exactement répétés (seuil initial
   de 64 octets), sans enlever les chemins, alternatives ou métadonnées.
3. E3 · Lecteur indépendant et tests de corruption. Exiger une égalité
   octet par octet du JSON canonique reconstruit avec chaque réponse D4.
4. E4 · Comparer JSON, texte balisé, tables et hybride. Inclure dictionnaires
   et syntaxe, conserver les surcoûts et vérifier chaque décodage.
5. E5 · Ventiler les coûts cl100k_base par architecture et mode, contrôler
   les témoins sur les données reconstruites. Référence intégrale D4 de
   366200 tokens, 46 faits sur 46 et 12 questions complètes. Référence
   à 2048 avant compléments de 77081 tokens après extension, 43 faits et
   8 questions complètes. Conserver les cas négatifs F6, V3, V4, V5.

Les requêtes sont comptées sans modification. Un lot de réponses regroupées
est un contexte hors ligne, sans économie présumée sur les appels effectués
en direct. Ni mesure de compréhension LLM ni nouvelle qualification RTL.
