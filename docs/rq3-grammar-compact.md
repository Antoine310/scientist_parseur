# 7I — Grammaire de sortie et coordonnées du pilote public

Base [#425](https://github.com/Antoine310/scientist_parseur/pull/425#issuecomment-7760104236).
Exploration rétrospective des anomalies 7G, sans génération, sans réserve
7E, sans changement du correcteur ni des résultats. Les paquets proposés
pour la suite restent à évaluer.

## Accessibilité de null

La sonde utilise le convertisseur JSON Schema et l'automate GBNF des
bibliothèques de llama.cpp b13072 sur le schéma sérialisé trié de 7G.
Elle consomme les caractères ASCII et exige une pile vide parmi les piles
encore possibles pour un document complet. Une absence de pile indique un
rejet. Les 46 réponses complètes sont acceptées et les deux troncatures
restent des préfixes incomplets.

Pour les dix sorties complètes D, modification hors ligne du seul littéral
de valeur. Les dix variantes avec null passent, les trente contrôles avec
la chaîne "null", false ou 2.5 échouent. La règle produite est
`value- ::= integer | null`. Les deux valeurs 2 et null sont donc possibles
au niveau caractère. La grammaire ne contraint pas la cohérence entre
cause et valeur. Le test ne rejoue ni le routage HTTP du serveur, ni le
masquage des tokens du vocabulaire, ni les logits ou le choix du modèle.

## Collision possible entre identifiants et lignes

Sur les reçus 7G évaluables, égalité ordonnée de la liste de citations
avec les identifiants des déclarations pour B 16/16 et C 0/14. Égalité
avec un chemin de C pour 12/14. Dans ces douze cas, les identifiants
18, 21, 24 correspondent aux lignes 4, 5, 6 de pilot.sv. Les nombres
restent des citations erronées. Une suite croissante peut aussi être
produite sans copie. Ces observations motivent une expérience contrôlée
et ne permettent aucune attribution causale.

## Deux variantes publiques à comparer

Les deux variantes gardent la consigne et les questions. N numérote
toutes les lignes originales avec un préfixe réversible L et le numéro
physique. P ajoute uniquement les deux chemins structurels du paquet C
convertis en lignes, identiques pour les quatre questions d'un même RTL.
Aucun filtrage par réponse ou résultat simulé. Le paquet conserve les
empreintes en dehors du message. Les fichiers publics et la consigne sont
épinglés par 7F. Les écritures physiques sont rapprochées du texte, de la
configuration et des deux vues. La projection est bornée à ce pilote
monofichier et à ses affectations sur une ligne. Elle omet notamment
les gardes structurées et les déclarations indexées. Le RTL les conserve.
Les chemins ne prouvent ni exécution, ni priorité, ni influence.

| Messages sur 16 questions | Octets JSON compact |
|---|---:|
| A original | 30 492 |
| N numéroté | 31 244 |
| P numéroté et chemins | 32 620 |
| B avec index | 49 740 |
| C avec index et MCP préchargé | 106 940 |

P ajoute 1 376 octets à N. La taille baisse de 69,5 % face à C avec
moins de faits explicites. Aucune mesure de tokens ou d'exactitude pour
N et P. Comparer A/N puis N/P à protocole fixé avant génération. Pour
isoler un effet des identifiants, prévoir aussi un témoin conservant
les mêmes faits avec des identifiants remappés. Préserver la possibilité
de citer des lignes erronées et les résultats négatifs.

## Reproduction locale

Depuis la racine du dépôt avec le [paquet 7G vérifié](rq3-local.md)
dans PACK. LIB désigne le dossier absolu extrait llama-b13072 de
l'archive épinglée dans scripts.pilot_model_access (SHA-256
`0480ff05e12f124999d0a00b2786026910b559f30973178c88272030afac5d38`).
SRC désigne les sources de ggml-org/llama.cpp au commit
`ad10e73c02be55c30a95a0ba1e71709fb47721ec`. Utiliser des bibliothèques
de confiance, ABI interne spécifique à cette révision. G++ 14.2.0 testé.
La projection ne nécessite aucun composant llama.cpp.

```bash
set -eu
python -m scripts.rq3_compact "$PACK/conditions" > compact.json
tmp=$(mktemp -d)
cp "$SRC/common/json.h" "$SRC/src/llama-grammar.h" "$SRC/include/llama.h" "$SRC"/ggml/include/gg*.h "$tmp/"
manifest="$PWD/scripts/rq3_grammar_headers.sha256"
(cd "$tmp" && sha256sum -c "$manifest")
g++ -std=c++17 -I"$tmp" scripts/rq3_grammar_probe.cpp -L"$LIB" -Wl,-rpath,"$LIB" -lllama-common -lllama -o "$tmp/probe"
python -m scripts.check_rq3_grammar "$PACK/run" "$PACK/conditions" "$tmp/probe"
```

SHA-256 de compact.json incluant le saut de ligne final
`40ed4e7e0e64370dcd9173d59f2e279b5e87e624c4164ecf7f28df48367248a0`.
Les tests Python isolent les mutations et refus. Le contrôle natif nécessite
la commande ci-dessus et reste distinct de la CI habituelle.
