# 7J — Comparaison exploratoire A, N et P

## Protocole figé avant génération

Base #426 dfc7605. Pilote public de développement, quatre variantes
corrélées et quatre questions par variante. [Paquets 7I](rq3-grammar-compact.md)
inchangés. N ajoute les numéros au RTL brut A. P ajoute à N deux chemins
structurels exprimés en lignes. Ni consultation interactive ni réserve 7E.

- Reprendre les 16 réponses A de [7G](rq3-local.md) après contrôle des
  requêtes, de la calibration, des empreintes et du profil. A est un témoin
  historique connu. Les temps ne seront pas interprétés causalement.
- 32 générations locales au maximum, sans dépense API. Ordre des variantes
  w4-0, w4-1, w8-0, w8-1 puis questions A à D. N avant P si la somme
  des indices de variante et question à partir de zéro est paire, sinon P
  avant N. Serveur neuf par essai, mêmes restrictions et limites que 7G.
  Qwen2.5-Coder-3B-Instruct Q4_K_M, llama.cpp b13072, CPU deux threads,
  graine 250, température 0, contexte 8 192, entrée 6 000, sortie 192,
  délai de génération 120 s. Aucun renvoi de requête incertaine.
- Critère principal inchangé 7D, valeur, justification et citations exactes
  ensemble sur 16 essais prévus par bras. Contrastes appariés N contre A
  et P contre N. Conserver les troncatures dans les dénominateurs sans
  noter le préfixe. Publier les composantes, abstentions, lignes inexistantes,
  coûts d'entrée et sortie et temps du serveur. Aucun ajustement du
  correcteur selon les réponses.
- Paquets adaptés après examen de 7G. Aucun test de supériorité ni
  extrapolation à un autre modèle ou processeur. La longueur varie avec
  le contenu et la génération contrainte reste celle de 7G. Dette de
  contrôle des identifiants remappés à faits constants.
