# Trois lots sur les métriques et le transfert au filtre OpenTitan

La base est la [#285 certifiée](https://github.com/Antoine310/scientist_parseur/pull/285#issuecomment-7564690777)
sur `fd7da6f09dbe451faea98cc90b4b4996c2741543`.
Le pilote a obtenu zéro identifiant invalide et quatre
réponses injustifiées par condition. Il motive une consultation
déterministe de candidats explicitement identifiés. La
[finalité v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
guide les trois lots.

| Lot | Axe et dette | Porte de sortie |
| --- | --- | --- |
| Métriques bornées | C1/H1/I1, `FUT-AGENT-01`, `FUT-MCP-01` | Lire un champ numérique exact avec révision, type et scope. Préserver la distinction entre zéro, fiche absente, mesure absente et portée incompatible. Contrôler la même réponse via l'API, la CLI et MCP. |
| Transfert au filtre OpenTitan | A1/D1/F1/G4/J1, `FUT-OT-01` | Comparer un filtre synchrone réel à une référence par suite d'échantillons. Ancrer les profils et le reset, vérifier par simulation et par induction avec mutant. |
| Exploitation et transfert des reçus | C1/F1/H1/K1, `FUT-EVIDENCE-BRIDGE-01` | Projeter les observations et preuves avec leurs prémisses et vérifier les nouveaux pointeurs. Tester la lecture typée sur ce corpus distinct des arbitres et des CPU. |

Les lots avancent en brouillon empilé, avec les 50 jobs
existants. Les preuves et résultats acquis sont référencés.
Le corpus final indépendant et l'évaluation de l'agent
interactif restent des jalons distincts de la feuille de route.

## Premier contrat de lecture

Un identifiant de fiche, un nom de métrique et les trois
champs de garde exacts sont nécessaires. Le type et la portée
sont des chaînes du catalogue. La révision désigne le RTL
amont. La réponse positive contient l'hypothèse, les limites
et le pointeur d'archive de la fiche. Une discordance de garde
refuse la valeur même si le champ existe. Les résultats
d'absence portent sur le catalogue chargé et sur cette
requête exacte. Le service ne déduit aucune nouvelle mesure.

## Parité de consultation

L'outil `rtl_evidence_metric` est enregistré si l'opérateur
charge explicitement un catalogue. La CLI équivalente est
`rtlprep evidence-metric`. Les cinq arguments sont
`item-id`, `metric`, `kind`, `revision` et `scope`.
Consulter d'abord le catalogue si les gardes sont inconnues.

Huit requêtes avec attendu indépendant sont rejouées sur les
trois transports. Elles comprennent quatre valeurs observées
ou archivées, une mesure absente, deux gardes incompatibles
et une fiche absente. La lecture de quatre valeurs ne mesure
pas la capacité d'un modèle à choisir l'ID ou la métrique.

## Contrat du filtre synchrone

L'IP `prim_filter.sv` est épinglée à OpenTitan
`fc1fb41c808f8d22a992c6e6240264126e4af788`, blob
`9878e5a861a6f789b6b164796d660ee1d8f93c42`. La licence
Apache-2.0 est épinglée avec le fichier. Les profils ont
`AsyncOn=0` et `Cycles=2,3,4`. La branche avec
synchroniseur et les autres valeurs restent hors périmètre.

L'oracle garde la valeur candidate et compte les échantillons
consécutifs, tandis que le RTL garde un historique de bits.
Pour chaque taille, rejouer tous les mots d'entrée de longueur
`Cycles+2` avec validation continue et validation alternée.
Le reset initialise chaque mot. Un cas dirigé bascule du bypass
au filtre après une suite d'échantillons constants. Les valeurs
de port sont contrôlées avant et après le front. Le négatif
modifie une sortie échantillonnée et doit être refusé.
Le jalon formel indiquera séparément ses prémisses et sa portée.

Verilator 5.040 observe respectivement 330, 782 et 1 810
valeurs de port, sans écart pour les 165, 391 et 905 cycles.
Les trois sorties perturbées sont refusées. Ces valeurs sont
des observations binaires discrètes. Le nombre de transitions
compte uniquement les sorties différentes de part et d'autre
du même front. Les vecteurs, traces, journaux de construction
et empreintes sont conservés dans `rtlprep-opentitan-filter-sim`.

## Contrat formel du filtre

Sur le chemin synchrone, l'entrée et le bypass sont
symboliques à chaque pas. Le premier échantillon d'horloge
impose le reset. Les resets suivants restent possibles. La
référence conserve une valeur candidate, une longueur de suite
saturante et la valeur qualifiée. Une relation inductive fait
correspondre la suite candidate aux derniers bits du registre
RTL. Les bits internes servent uniquement aux assertions.
La comparaison du port tient aussi pendant le bypass.

Chaque fenêtre a un témoin distinct de réactivation après une
suite de uns reçus pendant le bypass, avec une entrée revenue
à zéro. Un mutant qui gèle son modèle pendant le bypass doit
échouer. Le modèle est discret et binaire. Les synchroniseurs,
la métastabilité et les durées analogiques restent hors portée.

Les trois profils terminent par induction SBY/Bitwuzla.
Les témoins atteignent la réactivation aux pas 4, 5 et 6
pour les tailles 2, 3 et 4. Le mutant gèle la référence
pendant le bypass. Sa comparaison au port échoue au pas 5
pour la fenêtre 3. Ce contrôle n'active pas les assertions
sur l'état interne. Les spécifications SBY, états, logs
et VCD sont conservés dans `rtlprep-opentitan-filter-formal`.

## Contrat de projection du filtre

Pour chaque fenêtre, trois fiches distinctes pointent vers
la ligne JSON des observations, de l'induction et du témoin.
Les ZIP, rapports, fixtures et fichiers RTL sont reliés par
empreinte. Une seconde reconstruction des traces utilise
un historique glissant à la place du compteur de suite.
L'archive formelle doit contenir l'induction, le témoin et
l'échec prévu du mutant. Le mutant reste un contrôle, sans
fiche positive. Le nombre de témoins ne figure que dans
la fiche existentielle. L'induction n'a pas de métrique
numérique de couverture. Le catalogue est construit sur
deux archives figées. La qualification des deux CI reste
attribuée aux commentaires de certification de leurs PR.

Les archives `16352810062` (simulation) et `16352731538`
(formel) donnent neuf fiches vérifiées. Le contrôle
relit aussi les VCD échantillonnés. Il exige l'entraînement
en bypass suivi de la réactivation pour chaque témoin et
un désaccord visible au port pour le mutant.
Le catalogue `evidence/opentitan-filter-pr290.json` est
reproductible avec `python -m scripts.build_opentitan_filter_evidence`,
les deux ZIP et le checkout épinglé. `rtlprep evidence-catalog`
et MCP peuvent consulter le catalogue local. Les deux
empreintes de ZIP et les pointeurs restent contrôlables hors
ligne en fournissant les archives exactes.

## Contrat de vérification des reçus

Une requête rejouée sur le catalogue épinglé doit restituer
le même reçu JSON, y compris les types, les gardes et la
provenance. Une fiche qualifiée exige le ZIP de son seul
pointeur. Une réponse sans provenance exige zéro ZIP.
La vérification contrôle la correspondance avec le
catalogue et la résolution du pointeur. Le rapprochement
scientifique entre une métrique projetée et le résultat
brut appartient au constructeur du catalogue. Le contrôle
hors ligne ne relance ni simulation ni preuve.

Onze requêtes supplémentaires sur le filtre sont identiques
en Python, en CLI et sur le vrai serveur MCP stdio.
Les six champs présents correspondent aux trois comptes
d'observations et aux trois nombres de témoins. Les cinq
autres réponses sont deux mesures absentes, deux gardes
incompatibles et une fiche absente. La commande
`rtlprep verify-evidence CATALOGUE --metric-receipt REÇU`
accepte les liaisons `--archive ARTIFACT_ID=CHEMIN`.
Le Cloud a rejoué les onze reçus, dont huit pointeurs
résolus dans les deux ZIP. Six tests ciblés couvrent la
forme JSON typée, les altérations et la portée des
refus. La qualité des réponses d'un agent LLM reste à mesurer.
