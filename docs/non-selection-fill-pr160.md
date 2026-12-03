# PR160 — Population résiduelle et littéraux binaires de remplissage

Le runner compare les rapports #156–#159 produits à partir des mêmes octets d'AST, d'index et de graphe. Il vérifie leurs empreintes, chaque reçu d'occurrence et la disjonction des admissions avant de soustraire leur union. Le rapport donne les reçus encore ouverts, leurs familles syntaxiques et leur profondeur de conversion. Les refus précédents restent dans leurs rapports natifs.

Le contrat de remplissage exige une affectation ordinaire vers un signal nommé résolu exactement, de type `logic` non signé scalaire ou packed `[N:0]` jusqu'à 64 bits. Le RHS est directement un `UnbasedUnsizedIntegerLiteral` contextualisé au type de la cible. Sa valeur AST doit être uniforme sur toute la largeur et binaire. Les annotations de repliement doivent concorder. L'oracle de rejeu relit le token `'0` ou `'1` dans le RTL officiel épinglé via les coordonnées de l'AST, puis compare les valeurs et indices. L'oracle de population par pointeur et instance vient de la CI #159. L'empreinte complète des reçus dépend des noms de fichiers du rejeu et se vérifie entre rapports frères.

| Corpus | Résidu #159 | Sites de remplissage | Admis | Refus | Coordonnées | Résidu #160 |
|---|---:|---:|---:|---:|---:|---:|
| Cœur | 829 | 113 | 103 | 10 | 1 535 | 726 |
| ALU | 65 | 14 | 13 | 1 | 282 | 52 |

La fixture couvre le scalaire, les 64 bits, deux affectations NBA gardées et un refus `'x`. Quatre sorties binaires sont vérifiées par cocotb sur Verilator. Le refus quatre états relève de l'oracle AST. La formalisation des gardes et de la mise à jour NBA reste ouverte. Le rejeu caractérise les valeurs à l'évaluation du RHS et conserve le statut NBA. La couverture globale et l'influence fonctionnelle restent à établir.

Les cibles packed multidimensionnelles et le type agrégé nommé restent dans le résidu. Les tests Cloud donnent 14 cas ciblés et 3 552 tests au total. Le workflow membre conserve les 50 jobs historiques.
