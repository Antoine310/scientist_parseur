# Consigne de réponse commune au pilote public 7D

Pour la question fournie, retourner un seul objet JSON sans texte autour.
Les cinq champs suivants sont obligatoires. Les lignes sont celles de
pilot.sv, à partir de 1. Utiliser des entiers décimaux sans guillemets.

- `value` donne la valeur demandée ou `null` si elle est indéterminée.
- `cause` indique le mécanisme décisif parmi `reset`, `load`, `clear`,
  `hold` (maintien connu), `unknown_history` (maintien avec historique inconnu).
- `writes` énumère dans l'ordre d'exécution les numéros des lignes qui
  programment une écriture dans q à ce front, même si elle est supplantée.
  Utiliser une liste vide si aucune ne s'exécute.
- `load_trace` contient les trois valeurs de chosen, step et result dans
  cet ordre si une écriture de chargement s'exécute, même supplantée.
  Sinon utiliser `null`.
- `citations` est une liste sans doublon des lignes du calcul utilisé,
  du front, du reset et des conditions d'écriture utiles, y compris les
  alternatives écartées. Ne pas ajouter les déclarations.
