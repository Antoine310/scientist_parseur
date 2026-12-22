# Lot 5 après H17 · Que retrouve-t-on de l'autre côté d'un port ?

## Contrat préalable

Base [#549](https://github.com/Antoine310/scientist_parseur/pull/549).
Un utilisateur pointe une connexion dans le parent. Tous les témoins
reçoivent le même avantage de départ, à savoir l'instance enfant, son
fichier, le nom formel et le sens du port. Chercher dans le corps du module
les affectations actives qui lisent directement cette entrée à droite ou
écrivent cette sortie à gauche, même par champ ou indice. Unité commune
de notation par requête, le numéro de ligne de début de l'affectation dans
ce fichier. Les cas retenus ont des affectations sur une ligne. Mesurer
séparément les sites élaborés, car une ligne de generate peut en porter huit.
Une garde, un événement, un indice à gauche ou une mention dans un commentaire
ne constituent pas une réponse à cette question. Une liste vide ne dit rien
sur les autres rôles du signal.

- CVA6 RV64, toutes les connexions vers les six enfants externes de H16.
  Conserver aussi les refus du graphe historique, y compris les adaptations
  côté parent. Contrôler à part les 39 références historiques par identité.
- CV32E40P, les deux instances du même adaptateur OBI. Le paramètre
  TRANS_STABLE vaut 1 côté LSU (ligne 456) et 0 côté prélecture (ligne 151).
- Oracle manuel fixé d'après le RTL brut dans
  [lot5_oracles.py](../scripts/lot5_oracles.py), sans lire les réponses du
  moteur pour les produire. Geler les entrées, sorties et multiplicités,
  y compris les cas sans affectation directe. Conserver les faux positifs
  et les oublis, sans ajustement par question.
- Contrôle synthétique. Un même récepteur instancié deux fois avec des
  paramètres opposés, un signal local homonyme et un renommage côté
  parent. Le transfert actif doit atteindre la sortie via un intermédiaire.
  La variante annulée par XOR conserve un chemin structurel. Comparer les
  sorties sur les deux valeurs binaires et contrôler un mutant.

Séparer mots exacts, arbre syntaxique, syntaxe restreinte aux affectations
élaborées et relations de symboles. Distinguer recherche directe et
parcours complémentaire. Aucun appel de modèle, aucune utilisation de la
réserve. Expérience locale inspirée des mécanismes de HDLxGraph.

## Résultat sur les deux configurations

La sélection des branches élaborées suffit ici pour retrouver les bonnes
lignes. Sur les deux processeurs, le parcours relationnel n'ajoute aucune
bonne réponse directe à ce témoin. Pour CVA6, la syntaxe seule suffit déjà.
On ne sait pas encore ce qu'un modèle saura utiliser ni à quel coût.

| Méthode | CVA6 exactes / 64 | Lignes en trop | CV32E40P exactes / 44 | Lignes en trop |
|---|---:|---:|---:|---:|
| Identifiant exact dans le corps | 56 | 14 | 12 | 55 |
| Syntaxe et côté de l'affectation | 64 | 0 | 17 | 33 |
| Syntaxe et sites actifs | 64 | 0 | 44 | 0 |
| Relations de symboles | 64 | 0 | 44 | 0 |

Les quatre méthodes retrouvent toutes les lignes attendues. Une requête
est exacte si les ensembles de lignes coïncident, y compris pour 18 et 5
réponses vides. Les 14, 55 et 33 excédents sont des couples requête–ligne.
Par exemple, waddr_i participe à la garde ligne 55 des banques CVA6. Il
est intéressant de retrouver cette garde pour une autre question. Sur
CV32E40P, trans_addr_i apparaît aux lignes 100 et 157 du même fichier.
Seule la première est active côté données, seule la seconde côté instruction.

| Population | CVA6 RV64 | CV32E40P |
|---|---:|---:|
| Affectations du corps des enfants visités | 121 | 43 |
| Couples port–ligne attendus | 62 | 45 |
| Couples port–site élaboré attendus | 215 | 45 |
| Sites distincts touchés | 103 | 26 |
| Liaisons simples au parent, dont noms différents | 42 dont 28 | 35 dont 31 |
| Connexions historiquement exclues | 22 | 9 |

Les 39 références de H16 sont retrouvées sous **66 liens** dans les 103
sites CVA6. Une même expression peut lire plusieurs ports et une seule
ligne de raw_checker.sv peut désigner huit affectations. Aucun ajout au
dénominateur historique ni à G ou H. La recherche étend explicitement le
périmètre aux **trois fichiers enfants supplémentaires** de CVA6.

Les 31 exclusions demeurent. La recherche depuis le port formel fonctionne
aussi avec une expression, une constante ou une sortie ouverte côté parent.
Elle ne valide pas de traversée de ces connexions. Les quatre sorties ouvertes
de la prélecture ont un repère de broche, sans expression effective.
Le reçu de livraison du site 110 de instruction_obi_i, ligne 201,
reste refusé pour `operand_origin`. Retrouver la cible trans_ready_o
ne valide pas la restitution de son opérande.

## Méthode et contrôles après le port

Le [moteur](../rtlprep/hierarchy_search.py) utilise le lexeur SystemVerilog
sans commentaires et une borne commune de fin d'en-tête. Le deuxième témoin
lit les identifiants à droite et la base de la cible à gauche dans l'arbre
syntaxique. Le troisième reçoit en plus les positions actives, sans les
identités de symboles. Le dernier rejoint le port à son symbole interne
et parcourt les écritures à partir des lectures, ou l'inverse pour une sortie.
Les liaisons simples se consultent aussi depuis le nom hiérarchique du parent
avec `from_actual`. Une liste vide par cette voie ne conclut rien sur
les expressions complexes.

Le [pilote](../scripts/lot5_search.py) réélabore chaque configuration
avec pyslang 12.1.0, exige l'identité du recensement portable et sépare
les corps des adaptateurs de port. Il restitue configuration, empreintes,
fichiers, instance, ordinal, ligne et colonne, noms, sens, refus, candidats
de chaque méthode et arêtes. Une collision de symboles ou un cas non géré
dans ce périmètre interrompt la construction. Le parcours garde toutes les
affectations rencontrées et leur distance minimale jusqu'à quatre niveaux.
La frontière éventuelle est explicite. Le parcours réunit les champs et
indices sous leur symbole de base. Il ne tranche ni granularité binaire,
ni priorité, ni faisabilité des gardes, ni nombre de cycles.

Le [contre-calcul](../scripts/lot5_audit.py) repart des sites natifs,
de la table manuelle et des reçus. Il recoupe les broches dans le RTL parent,
les références historiques, les ordres et multiplicités, puis recalcule les
distances par couches et les scores des listes livrées. Le lexeur, la syntaxe
et l'élaboration partagent slang. Ce contrôle n'est pas une réplication
avec un autre frontal. Les réponses manuelles ont été établies sur des
cas de développement connus. Les contrôles complémentaires de distance ont
été ajoutés après exploration des chemins.

Trois [contrôles locaux Icarus](../scripts/lot5_controls.py) précisent
la portée des liens.

1. Un signal renommé alimente deux instances. La syntaxe active ajoute
   dans chacune une lecture d'un homonyme local ligne 12. L'identité
   de déclaration l'écarte. Un second renommage conserve les réponses.
   Les deux chemins atteignent la ligne 8. Sur les deux entrées binaires,
   les sorties sont 00 puis 10. Le XOR annule la donnée dans la seconde
   instance. Le mutant OR donne 00 puis 11.
2. Sur les seules équations CVXIF authentifiées des lignes 43, 48 et 61,
   les huit combinaisons de valid_i, flush_i et issue_ready_i confirment
   la table attendue. Depuis valid_i, la ligne 48 est à distance un,
   les lignes 43 et 61 à distance deux. Avec valid_i à 1 et flush_i à 0,
   issue_ready_i distingue 110 de 111 dans l'ordre issue, register, commit.
   Il s'agit de validités locales. Aucun retrait architectural n'est établi.
3. Deux exemplaires du module OBI officiel inchangé, avec entrées réduites
   aux signaux utiles. En prélecture, suivre 157, 189 puis 165. L'écriture
   de la ligne 189 est non bloquante. Côté LSU, suivre 100. Sur 32 motifs
   d'adresse à un bit, vérifier avant chaque front la prise, l'attente
   puis l'octroi, soit 96 observations d'adresse, disponibilité et requête
   sur les deux exemplaires. L'entrée du module stable reste constante
   pendant l'attente. La variante tamponnée conserve l'adresse initiale
   malgré le changement de son entrée. Le banc isole le module, sans
   imposer l'alignement ni les contraintes du processeur.

## Rejeu et limites

Utiliser les [cinq archives et racines RTL du lot 3](lot3-hybride.md),
la chaîne OSS CAD Suite du 18 novembre 2026 et l'environnement Python
épinglé. Les sorties restent hors Git. Depuis la racine du dépôt, définir
P pour le répertoire des rapports, R pour CVA6, C pour CV32E40P et OUT
pour un répertoire temporaire.

```bash
set -eu
timeout 75 python -m scripts.lot5_search "$P" "$R" cva6-rv64 "$OUT/cva.json"
timeout 75 python -m scripts.lot5_search "$P" "$C" cv32e40p "$OUT/cv32.json"
timeout 45 python -m scripts.lot5_audit "$P" "$R" cva6-rv64 "$OUT/cva.json"
timeout 45 python -m scripts.lot5_audit "$P" "$C" cv32e40p "$OUT/cv32.json"
timeout 65 python -m scripts.lot5_controls "$C" "$R" >"$OUT/check.json"
sha256sum "$OUT/cva.json" "$OUT/cv32.json" "$OUT/check.json"
python -m pytest -q tests/test_lot5_search.py
```

| Sortie | SHA-256 local |
|---|---|
| cva.json | `0d05dbdeebacc86022faf1117ef4b6c48ccbc8bb898e1f5b67b0c48b73a2c145` |
| cv32.json | `49faffed35440f35a072018e2b2992839debb7bb72bc11191f812ace455ddf03` |
| check.json | `7ce7c61c4b3edb1cb7125456b207807dd4549058a56743519a3488b7354721cb` |

Le premier passage CV32E40P a refusé les quatre broches ouvertes, faute
d'expression à localiser. Le repère de connexion nommée est à présent
distinct de celui de l'expression. Les 44 requêtes sont conservées.
Contrôles supplémentaires sur copies locales des deux rapports, dix
altérations par profil rejetées (requête, liaison, refus, NBA, ordinal,
broche, lien historique, distance, frontière et total d'excédents).

Bornes actuelles du banc, une définition par fichier, connexions nommées,
affectations simples sur une ligne, pas d'appel dans les membres droits
étudiés. Pas de recherche libre depuis un énoncé, de mesure du classement
interactif ni de bénéfice LLM établi. Ne pas généraliser à d'autres
configurations. Au lot 6, garder la syntaxe active parmi les témoins,
isoler le coût de l'élaboration, la recherche et la livraison au modèle.
Geler les budgets et les tâches indépendantes avant la comparaison.
