# Trois lots après la mesure de complétude v1

Le moteur reste la priorité. Les expériences de
représentation reprennent les inventaires et la qualification
acquis. Les numéros donnent un ordre de travail indicatif.
Chaque nouvelle admission doit conserver sa provenance,
ses prémisses, ses contrôles négatifs et son dénominateur.

| Lot | PR cibles | Contrat et critères de sortie |
| --- | --- | --- |
| Mesurer le progrès et rapprocher les ports | #304–305 | Comparer deux mesures du **même profil et de la même population**. Expliquer par occurrence chaque transition de présence et de fidélité. Pour les ports, commencer par les constantes et les liaisons ouvertes, puis les sélections fixes. Exiger une déclaration de port résolue, une direction et la borne exacte. La référence garde les branchements même quand le graphe ne produit aucune arête. |
| Rendre explicite toute hiérarchie active | #306–307 | Recenser les branches et itérations avec et sans instance enfant. Traiter un sous-ensemble reproductible de `InstanceArray` selon les données disponibles. Prévoir des cas négatifs avec indice ambigu, bloc inactif, tableaux imbriqués et identités homonymes. Confronter chemins et cardinalités à un second frontend avant extension à un autre CPU. |
| Qualifier les faits de valeur et d'événement | #308–309 | Relier la preuve ou l'observation à l'occurrence, à la propriété et à la configuration exactes. Commencer par une relation de bits binaires et un échantillonnage sur événement isolé. Exercer des prémisses manquantes, une valeur mutée et les événements simultanés. Différencier statuts de présence, preuve locale et contre-exemple. |

## Base de mesure

Le décodeur CVA6 et le compteur OpenTitan fournissent six
et huit connexions partielles dans la première mesure.
Leurs cinq instances sont rapprochées entre Slang et
Verilator. Les populations restent distinctes. Les
paramètres, conversions, événements et branches restent
visibles dans l'inventaire, y compris les familles dont la
première version ne rapproche pas encore les sorties du moteur.

Les suites doivent détecter deux régressions distinctes.
L'une perd une disposition pour une occurrence existante.
L'autre change le profil ou le dénominateur de référence.
Le premier cas doit signaler l'omission à identité constante.
Le second impose une nouvelle comparaison scientifique et
la conservation de la référence précédente.

## Évaluation IA

Un nouvel essai peut reprendre une vue quand le contrat
moteur a gelé sa portée. L'ancienne évaluation reste une
référence sur son moteur exact. Les questions réservées
suivantes doivent permettre de distinguer les défauts de
sélection et de représentation des erreurs du modèle,
en conservant RTL brut et recherche textuelle.

## Premier jalon du lot ports

La commande compare les dispositions sous configuration
et empreinte d'inventaire exactes.

```bash
python -m rtlprep completeness-diff avant/completeness.json après/completeness.json --out delta.json
```

Le résultat conserve les matrices de transition par
famille, les identités modifiées, les refus des vues
et les deux empreintes des fichiers. Les déplacements
de pointeurs dans les vues et la vérité des propriétés
restent hors de cette comparaison de dispositions.

## #305 — contrat préalable de liaison

À inventaire v1 inchangé, ajouter une vue optionnelle de bornes élaborées.
Exiger une déclaration locale unique, sa direction, son identité, et soit
l'absence d'expression sérialisée, soit les coordonnées binaires ordonnées
du parent. Aucun niveau logique supposé en cas de port ouvert.
Oracle manuel de port_bounds.sv, bits de poids faible en premier, formels
data[1,2,3], flag[0], valid[0] dans chaque lane.

| Instance | data en entrée | flag en entrée | valid en sortie |
| --- | --- | --- | --- |
| a | bus[2,3,4] | 1 | ouvert |
| b | 1,0,1 | ouvert | out[2] |
| c | bus[1,2,3] | refus dynamique | out[0] |

Refuser les déclarations discordantes, ambiguës et les adaptateurs invalides.
Contrôler aussi les six connexions du décodeur CVA6 et les huit du compteur
OpenTitan contre le câblage source. Garder les arêtes historiques séparées,
les refus et la fidélité non évaluée. Budget du composeur existant, aucun
nouveau job ni simulation nécessaire pour cette question structurelle.

## #306 — oracle préalable des branches actives

Sur active_scopes, attendre neuf chemins sous le top sans aucune
instance enfant. odd, odd[3], odd[1], leurs deux blocs live,
even, even.lane, even.lane[0], even.lane[2]. Aucun dead actif.
Sur prim_count attendre gen_cnts, ses itérations 0 et 1,
respectivement gen_up_cnt et gen_dn_cnt sous celles-ci. Comparer les
ensembles et cardinalités à Verilator XML. Rejeter doublons, branches
inactives, indice perdu ou ambigu. Sur les deux d_i d'OpenTitan,
exiger l'identité lexicale du paramètre implicite et son accord avec
la constante du sélecteur. Attendre cnt_d_committed[k][0,1] pour k
dans {0,1}. Aucun autre changement de liaison attendu.

## #307 — oracle préalable des tableaux

Fixture array_bounds. Attendre sous le top deux tableaux et six chemins.
Pour chaque bit j du bus data[2:0], les éléments sont down[3+j] et up[4-j].
Confronter les noms des six entrées à Verilator aplati et les indices aux
sélections du bus. L'ordre des objets JSON ne doit rien changer. Refuser
les indices dupliqués, absents, le broadcast sans témoin de découpage,
les tableaux imbriqués et les homonymes ambigus. Aucun succès global de
l'index ou du graphe n'est déduit de ces chemins.

## #308 — oracle préalable de valeur

Rattacher au complément de compressed_decoder.sv:719 (affectation
ligne 708) une propriété observable sur le port, dans la configuration
épinglée de #301. C.J produit JAL x0, donc bit de destination 7 nul
pour les 2 048 encodages 0xa001 | (n << 2). L'origine statique est
l'inverse du bit 15, toujours à un sur ce domaine. Le modèle constant
zéro est indiscernable, la polarité opposée doit diverger 2 048 fois.
Un bit 7 observé muté doit produire un contre-exemple local, une trace
incomplète ou une provenance incorrecte doit empêcher la qualification.
Ne déduire ni exécution interne, ni influence, ni couverture des deux
polarités, ni preuve formelle. Laisser inchangée la présence.

## #309 — oracle préalable des événements

Sur sampled_nba_paths, démarrer 32 essais selon q initial et quatre
contrôles binaires. Cinq phases par essai. Mise en place des données,
front montant isolé (late ? second_data : early ? first_data : q),
front descendant sans écriture, assertion asynchrone isolée (q=0),
désassertion sans écriture. Attendre 32 observations par occurrence
d'événement et 96 contrôles sans déclenchement distincts. Vérifier
l'ordre, la continuité et la stabilité aux fronts. Refuser fronts
simultanés, contrôles instables, phases dupliquées et jeux incomplets.
Une mutation de la sortie doit rester détectable. Aucune visibilité
directe des écritures internes ni généralisation aux courses.

## Revue des lots après #309

Les résultats ci-dessous sont locaux. Les commentaires de certification sur
les PR sont les reçus permanents pour les SHA finaux, les CI et leurs archives.
Le cheminement de la référence à la représentation puis à la fidélité reste
séparé. Aucun ancien dénominateur ni résultat négatif n'est remplacé.

| Axe | Avancée de ces lots | Limite et suite |
| --- | --- | --- |
| A | Différences à inventaire constant et localisation par identité | Une empreinte identique ne garantit pas la vérité d'un fait |
| B | Bornes de ports binaires, liaisons sans expression et sélections fixes | Refus dynamiques, conversions et agrégats à inventorier |
| C | Reçus et observations par occurrence | Rendre la jointure persistante et contrôlable hors CI |
| D | Générations sans enfant, tableaux directs, deux événements | PR52-HIER-01, PR127-GEN-ARRAY-01, PR31-EVENT-01 et PR65-PATH-01 restent ouverts |
| E | C.J de la configuration RV32 épinglée | Ni retrait architectural ni validation CPU globale |
| F | Confrontation aux ports, discordance mutée détectée | Aucun nouveau théorème formel, distinguabilité à renforcer |
| G | Même adaptateur sur décodeur CVA6 et compteur OpenTitan | Élargir les configurations sans extrapoler aux architectures entières |
| H | Identités et périmètre utilisables dans de futures réponses | Aucune nouvelle exposition MCP démontrée |
| I | Protocole par niveaux de capacité intégré | Aucun essai ni bénéfice présumé, garder les tâches réservées |
| J | Aucune nouvelle propriété de sécurité évaluée | Les vérifications défensives dédiées restent ouvertes |
| K | Oracles préalables, scripts et archives dédiées | Rejouer les contre-audits à chaque changement des données pertinentes |

**Écarts et décision.** La hiérarchie active a permis de résoudre les deux
indices refusés de prim_count. Pour les tableaux, le XML non aplati ne
distingue pas les cellules. Le contrat porte donc sur les alias aplatis.
Sur C.J le bit est constant sur le domaine, d'où la nécessité d'un contrôle
de distinguabilité avant toute affirmation d'influence. Poursuivre le moteur
après revue, avec les quatre priorités suivantes.

1. Propager les identités de tableaux qualifiées vers un index optionnel.
   Exiger bijection référence/index et refus conservés sur les autres cas.
2. Séparer la disponibilité des vues par instance. Une branche opaque doit
   rester visible sans masquer les faits sûrs d'une branche indépendante.
3. Étendre l'indexation des ports au découpage vectoriel et mesurer sur une
   seconde configuration épinglée, avec oracle de bornes et mutants.
4. Qualifier une propriété binaire sur les deux polarités et exposer le
   contraste entre modèles indistinguables et distingués, avant usage MCP.

### Rejeu ciblé après préparation des corpus épinglés

Avec les versions du workflow cva6-compressed-decoder, utiliser des dossiers
de sortie neufs. Les chemins des dépôts sont des arguments locaux.

```bash
python -m scripts.run_completeness_transfer --cva6 "$CVA6" --opentitan "$OT" --out "$R/transfer"
python -m scripts.check_structural_details "$R/transfer" "$R/structure.json"
python -m scripts.check_array_paths "$R/arrays"
python -m scripts.run_packed_complement --cva6 "$CVA6" --input-dir "$R/transfer/cva6/slang" --out "$R/complement"
python -m scripts.qualify_value "$CVA6" "$R/transfer/cva6/slang" "$R/complement" "$R/value.json"
python -m scripts.run_sampled_nba --out "$R/nba"
python -m scripts.qualify_events "$R/nba" "$R/events"
```

La commande completeness sans option conserve les dispositions v1.
Avec --structural-details, un refus supplémentaire figure dans
structure_refusal. Une entrée représentée conserve ses anciens localisateurs.
Les deltas d'observation portent seulement sur la propriété et le domaine
inscrits dans evidence. Un rapport partial interdit de conclure à une vue
globale disponible.
