# H14 · Sortie native sans sélection thématique

Contrôle hors ligne sur le CVA6 RV64 de [H13](h13-cva6.md), parent
376cffe9ac49f12565d82a33490025695351c4f3. H13 D mélangeait une recherche
lexicale et des faits ciblés. Ses économies ne mesurent donc pas à elles
seules la contribution de la représentation.

E sérialise en JSON compact tous les enregistrements items, facts et
decisions du rapport rq-nba-decisions des trois instances de issue_stage.sv,
scoreboard.sv et issue_read_operands.sv. Aucun filtrage par nom de signal,
question, résultat ou statut. La configuration et la légende des fichiers
accompagnent le contenu. Les métadonnées globales du dépôt ne sont pas
répétées. Le moteur travaille sur le design élaboré, les ports sont
attribués au parent qui les connecte. Des références externes peuvent
subsister sans leur définition. Le JSON contient les lignes de gardes
déjà présentes dans les faits. Aucun extrait supplémentaire.
Ce contrôle ne couvre ni les autres rapports ni toutes les constructions RTL.

Le constructeur sélectionne par instance. Le contre-contrôle relit le JSON,
compare le multiensemble des ports et les faits par origine physique, puis
les décisions par propriétaire retrouvé. Même rapport en entrée, donc
aucune validation indépendante de sa fidélité au RTL. Un site non localisé
dans ces instances ferait échouer cette réconciliation.

* 151 ports dont 22 exclus, 138 faits physiques et 13 décisions dont
  12 chemins locaux et un refus partial_target. Unités distinctes.
* Même introduction et mêmes 12 questions que H13. A est identique
  octet par octet aux 12 messages historiques. E a une légende dédiée.
  Avec cl100k_base, A demande 289 440 tokens et E 525 348 (+81,50 %).
  Comptage local des entrées uniquement. Les 289 288 de H13 sont une
  mesure fournisseur différente. Au tarif historique de 1 USD par million
  en entrée, E représenterait environ 0,53 USD avant sorties, sous réserve
  de la tokenisation réelle. Aucune génération ni dépense H14.
* Pour 26/36 faits demandés, une ligne acceptée par le barème H13 se
  trouve dans un site de port, une affectation, une garde, un test ou une
  écriture de décision. 5/12 questions ont trois intersections. Les
  enveloppes de processus et références indirectes sont exclues de ce
  diagnostic. Un recouvrement ne garantit aucune réponse ni citation
  correcte. Son absence ne démontre pas une perte sémantique.

## Reproduction

Utiliser les rapports, sources et rangs épinglés par scripts.h11_search
et rtlprep.offline_tokens avec tiktoken 0.12.0. Depuis la racine du dépôt

```sh
python -m scripts.h14_unfiltered "$P" "$R" "$RANKS" > /tmp/h14-plan.json
cmp /tmp/h14-plan.json benchmarks/h14/plan.json
python -m scripts.h14_audit "$P" "$R" > /tmp/h14-anchors.json
cmp /tmp/h14-anchors.json benchmarks/h14/anchors.json
python -m pytest -q tests/test_h13.py tests/test_h14.py
```

P désigne le répertoire des rapports, R la racine CVA6 et RANKS
l'archive js-tiktoken-1.0.21.tgz. Le barème intervient après construction.
Prochaine étape, isoler la redondance du format via une sérialisation
réversible des mêmes données. Conserver E comme contrôle négatif de coût.
Comparer les réponses sous budget explicite et conserver les cas ambigus
de H13. Aucune conclusion sur la qualité LLM à partir du volume seul.
