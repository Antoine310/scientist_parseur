# O8-G13–G15 — Témoin RTL par blocs R1b

Préenregistrement avant mesure. Conserver intégralement les conditions
R0–R4 de #496. Comparer les messages R1b aux mêmes 14 consultations,
avec le même texte de question, la même numérotation et le même guide RTL.
R1b ne voit que les fichiers et les derniers noms d'instances demandés.
Il ignore les noms des ports, les expressions, les réponses, les coordonnées
des oracles, le graphe et les résultats de l'élaboration.

- #497 reconnaître des blocs candidats par lexèmes sur le banc. Garder les
  collisions de noms. Livrer toutes les lignes physiques des instanciations
  simples, y compris paramètres et ports non demandés. Dédupliquer les
  lignes communes. Pas de repli implicite sur les fichiers entiers.
- #498 transférer aux six questions CPU sur les manifestes épinglés.
- #499 contrôler séparément la présence des lignes manuelles dans les bons
  blocs, comparer le coût des messages et les intersections admissibles
  à 2 048 et 8 192 tokens. Conserver les échecs et les ambiguïtés.

Le périmètre couvre les expressions directement raccordées. Aucune
recherche de déclarations transitives, d'influence ou de comportement.
La présence de la ligne est nécessaire pour la citation, elle ne garantit
ni l'identité hiérarchique ni une réponse exacte. La taille des blocs,
le nombre d'instances et le corpus varient ensemble. Aucune conclusion
causale sur la hiérarchie. Préserver la réserve H et les dettes A–K.
Aucune inférence ni décision de routage.

## #497 · O8-G13 — Sélectionner les instanciations par lexèmes sur le banc

Base #496 af1209c12d94cc98c262416c83382302eecd8d8b. Huit consultations de 95 à 152 tokens sur quatre questions répétées. R1b conserve les lignes physiques et les homonymes sans utiliser les ports ni résoudre les chemins. Première exécution locale bloquée par un PYTHONPATH incomplet puis réussie avec pyslang 12.1.0.

Validation locale, actionlint et pytest (4747 passed, 10 skipped in 17.56s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Transférer le témoin syntaxique aux deux CPU.
