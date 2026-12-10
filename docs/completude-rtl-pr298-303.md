# Identités élaborées et mesure de la complétude

La [#297 certifiée](https://github.com/Antoine310/scientist_parseur/pull/297#issuecomment-7583770645)
a constaté un refus sur les instances répétées du compteur
OpenTitan. L'expérience et son moteur restent figés
sur le commit certifié pour le rejeu de ses paquets.

## #298 · Première identité de boucle generate

Le cas de développement distinct contient des indices
4, 1 et −2 et deux branches nommées. L'oracle source
fixe les chemins, leurs rattachements et les types
des ports avant l'implémentation. Une instance dans
une boucle active reçoit son indice du paramètre
implicite local issu de l'élaboration. Le nom seul,
l'ordre de parcours et le numéro de construction
sont insuffisants. Les preuves individuelles viennent
aussi des sélections de scope du frontend Slang et
des observations Verilator des trois ports de sortie.

Le premier contrat couvre une boucle nommée qui
contient une instance active. Les blocs sans instance
conservent leurs représentations historiques.
`InstanceArray` et les scopes sans identité démontrée
gardent des refus distincts. Aucune adresse de l'AST
n'entre dans les noms persistés.

## #299 · Inventaire de référence permanent

Le premier périmètre inventorie instances, branches
generate, déclarations, affectations et connexions
dans une élaboration explicite. Le recensement
génère son propre ensemble d'occurrences à partir
des sorties du frontend, avec pointeurs AST et ancrages
source. Aucun filtre de la représentation RTLPrep
ne fixe le dénominateur. Les écarts de l'oracle ou
les budgets d'extraction rendent le rapport incomplet.

Le rapprochement doit séparer la présence et la
fidélité. Des reçus comparables font ressortir les
faits représentés, partiels, non supportés, hors
périmètre avec motif et omis. Les preuves locales
sont rapportées sur une dimension distincte et par
propriété. Les ensembles d'identités et les comptes
par famille doivent se réconcilier exactement.

## Suites prévues

Les prochains contrats transfèrent la mesure sur
plusieurs architectures, réduisent les refus par
famille, puis confrontent des faits temporels et les
vues destinées aux agents sur des tâches réservées.
