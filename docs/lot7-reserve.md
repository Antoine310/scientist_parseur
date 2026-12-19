# Lot 7 après H17 · Réserve d'applications

## Contrat préalable à la construction

Conserver le [protocole #551](lot6-protocole.md) et son empreinte.
Le [plan de validation](../benchmarks/lot7/plan.json) complète la
spécification des contrôles avant construction du RTL. Aucun accès payant
ni changement du moteur. GitHub public ne reçoit que les engagements
agrégés, le code générique, les tests fictifs et le bilan.

Construire hors Git douze lignées originales. Pour chacune des tâches
documentation, diagnostic et modification, deux familles CSR et deux
hors CSR. Une seule source de référence par famille, deux valeurs d'un
paramètre binaire et les mêmes stimuli dans chaque paire. Vérifier un
contraste effectif. Unité statistique familiale. Ne rien choisir en
fonction de la réponse du moteur. Exclure les familles publiques, les
anciens pilotes et les réserves 7E et H. Comparer les sources, les formes
normalisées et les tâches, puis examiner les recouvrements conceptuels.
Un écart de texte ne garantit pas l'indépendance.

- Documentation, niveaux 1 et 2. Contrôle monofichier et description
  multi-signal avec affectations, gardes, priorités et provenance.
- Diagnostic, niveaux 3 et 4. Localisation au-delà du port, plusieurs
  frontières hiérarchiques, renommages, homonymes et séquences de fronts.
- Modification, niveaux 5 et 6. Quatre petits processeurs programmables de
  recherche avec état, mémoire et compteur de programme. Deux demandes
  indépendantes par configuration, chacune sur une copie de la base.
  Vérifier la modification locale puis son intégration par exécution de
  programmes. La validation reste limitée aux architectures construites.
- Par configuration, une troisième question laisse un bit d'entrée inconnu.
  Exiger deux historiques légaux compatibles à observations distinctes et
  une justification. Toute absence de réponse reste un échec.

Écrire séparément le modèle exécutable de référence avant les sources.
Geler sources, programmes, oracles, témoins, références de modification
et barèmes avant confrontation. Conserver les échecs et expliquer chaque
révision. Comparer huit fronts utiles après reset sur 256 séquences
communes par famille et quatre sondes par configuration, dans deux
simulateurs. Sur les processeurs, le programme est lu à l'adresse du
compteur observé. Compter une séquence une fois, même si deux simulateurs
la rejouent. Pour chaque changement, exiger un effet voulu, une
non-régression et un refus effectif de l'opération non autorisée. Réfuter
le contrôle négatif qui omet la condition d'autorisation. Compléter par
une équivalence SAT bornée des observables avec la base, sur quatre
fronts après reset sans activation autorisée de l'extension. Interdire
toute promotion de ce contrôle en preuve générale de sécurité.

La comparaison de modèles est bloquée. Préparer uniquement les émissions
de développement du protocole à blanc, sans communiquer de corrigé à un
candidat. Une réponse de référence relue par son propre barème ne constitue
pas une évaluation indépendante. Ne jamais exécuter une modification
proposée par un candidat dans le lecteur de la réserve.

## Gel privé avant confrontation

[Plan 30becaf](https://github.com/Antoine310/scientist_parseur/commit/30becaf).
L'engagement des entrées est le SHA-256 de la concaténation du nonce privé
de 32 octets et des octets du manifeste interne des sources, oracles,
stimuli, questions, barèmes et programmes de reproduction.

`509358382f5497689c1d70cfb2b7bc983453110116b5985f0a5fe6bd9731e345`

Deux propositions successives de stimulus de modification ne distinguaient
pas la base et la version modifiée dans les deux configurations. Le contrôle
sur spécification seule les a rejetées avant l'écriture du RTL. Un stimulus
commun discriminant a été fixé, sans modifier la règle de transition.
Les tables logicielles ont été figées avant les sources. Ce premier
engagement précède les simulations et ne certifie aucun de leurs résultats.

## Réserve scellée

L'[engagement avant simulation](https://github.com/Antoine310/scientist_parseur/commit/b0496e9)
reste inchangé. Le [reçu final](../benchmarks/lot7/receipt.json) engage
également les deux jeux de traces observées, les contrôles formels et
l'inventaire de séparation. Le [lecteur](../scripts/lot7_reserve.py)
n'exécute aucun fichier privé. Il contrôle l'empreinte globale salée, les
identités des cellules, les paires de configurations, les valeurs cachées,
les traces, les effets des modifications et les bornes des citations.

| Tâche | Familles CSR | Familles hors CSR | Configurations | Questions | Dont indéterminées |
|---|---:|---:|---:|---:|---:|
| Documentation | 2 | 2 | 8 | 24 | 8 |
| Diagnostic | 2 | 2 | 8 | 24 | 8 |
| Modification | 2 | 2 | 8 | 24 | 8 |

Chaque configuration donne deux questions déterminées et un témoin
indéterminé sur le circuit original. Une seule question de niveau 1 à 6
par configuration concernée, soit huit par niveau. Les 24 contrôles
d'abstention partagent volontairement leur formulation. Ils présentent
deux historiques qui ne diffèrent que par un bit. Stimuli et questions
sont communs aux deux profils d'une famille. Les 24 traces collectives
de base sur 256 séquences diffèrent. Aucune hypothèse de 72 observations
statistiquement indépendantes.

### Contrôle de séparation

Le [contrôle](../scripts/lot7_overlap.py) sur les références locales au
moment du gel recense 275 objets RTL historiques Git, 260 fichiers des
configurations CVA6 et CV32E40P et 16 configurations des réserves 7E et H
dont les manifestes concordent. Les 64 fichiers RTL distincts des sources
et variantes privées ne présentent aucune égalité exacte ou normalisée
avec ces trois ensembles. Le contrôle complémentaire des formulations
porte sur les fichiers de benchmarks et les tâches 7E/H. La comparaison
normalisée est textuelle, par retrait des commentaires, numérotation des
identifiants et neutralisation des littéraux. Le recouvrement maximal
de deux lignées de base par ensembles de neuf jetons consécutifs est
de 17,65 % (indice de Jaccard). C'est un diagnostic descriptif.

Les cas partagent un format d'observation et des conventions de test.
La revue distingue notamment état de contrôle et acheminement de données,
décision locale et chaîne avec état, ainsi que quatre organisations
distinctes de calcul. Regrouper les variantes d'une même source reste
indispensable. Les quatre processeurs ont une mémoire de programme externe
et un jeu d'instructions expérimental. Cette réserve synthétique ne mesure
ni une ISA standard ni la difficulté d'un dépôt industriel. Le même auteur
a conçu les circuits et spécifié les oracles séparément. Aucune expertise
tierce, recherche exhaustive de clones ni garantie d'absence de contamination
dans les données d'entraînement.

### Confrontation privée

Les 24 bases, 16 modifications de référence et 16 contrôles négatifs
donnent 56 variantes. Pour chacune, 256 séquences communes puis quatre
sondes de huit fronts utiles après reset. Icarus 14.0 devel et Verilator
5.040 concordent séparément avec les **116 480** observations attendues.
Les deux simulateurs partagent le banc. Les 40 compilations de processeur
signalent chacune un élargissement de l'index de programme de quatre
à trente-deux bits dans le banc Verilator. Le lint des 40 unités isolées
passe sans cet avertissement. Aucun RTL épinglé modifié.

Les 16 changements ont chacun un effet sur leur sonde. Sur les 4 096
couples changement–séquence commune, 2 961 trajectoires ne prennent
aucune instruction autorisant l'extension. Elles conservent toutes la
trace de base. Pour 386 d'entre elles, le mutant sans contrôle d'autorisation
produit une trace différente. Sur les 1 135 autres trajectoires, 572
montrent un changement observable. Une autorisation ne garantit pas
un changement de valeur. Les contrôles utilisent les adresses du PC
de la base jusqu'à la première autorisation.

Yosys SAT 0.71+50 vérifie l'égalité des observables et du PC sur les
quatre fronts utiles après reset pour les 16 extensions en excluant
uniquement leur activation autorisée. Les 16 mutants sont réfutés.
Le lecteur contrôle aussi l'absence de commande autorisée et la présence
d'une commande refusée dans les témoins. Le bus symbolique peut changer
librement. La simulation utilise en complément une mémoire de programme
adressée par le processeur. Ni X/Z, ni propriété au-delà de la borne,
ni exhaustivité fonctionnelle générale ne sont établis.

## Essai à blanc prévu après scellement

Geler le lecteur et le calcul des entrées avant leur application aux
questions. Objectif opérationnel, vérifier l'isolation, le format de
réponse et l'ordre de grandeur du budget d'entrée. Utiliser uniquement
les fichiers de base de la configuration courante et un seul énoncé par
message. Aucune exécution de texte de candidat. Aucune inférence.

Le pilote du lot 6 exige des instances et des empreintes précises des
deux anciens processeurs. Ne pas modifier ces contrôles pour faire passer
la réserve. Mesurer séparément trois témoins de préparation à fichiers
constants avec le moteur historique inchangé sur les 24 bases.

- RTL numéroté intégral, consigne, stimulus et format.
- Même entrée avec l'index complet produit par build_index.
- Même entrée indexée avec les arêtes directes du graphe de dépendances,
  sa version, ses compteurs, avertissements et limites. Pas de sélection
  selon l'énoncé, ni de remplacement silencieux en cas d'incompatibilité.

Compter les entrées entières avec cl100k_base aux plafonds du lot 6.
Ventiler par cellule sans publier d'identifiant ni de résultat par tâche.
Conserver les coûts de construction séparément. Ne pas optimiser les
formats sur la réserve. Le rapprochement des lignes témoins avec les
repères physiques des arêtes est un contrôle auxiliaire de localisation.
Il ne mesure ni fidélité sémantique ni influence fonctionnelle.

Le lecteur vérifie seulement la trace ou les deux témoins et la présence
des ancres demandées. Consigner les citations supplémentaires. Réserver
la correction de l'explication et de la modification à une revue
indépendante avec exécution autorisée sur copie. Ne pas convertir en
succès strict un autocontrôle des réponses de référence.

## Résultats de l'essai à blanc

[Lecteur et conditions avant mesure](https://github.com/Antoine310/scientist_parseur/commit/fc16133).
Le [producteur](../scripts/lot7_dry.py) numérote le même RTL intégral
dans les trois messages. Il ajoute l'index, puis le graphe structurel.
Les chemins de consultation spécifiques du lot 6 restent à qualifier
séparément. Slang 12.1.0+42710c788 a élaboré les 24 bases. Le graphe
livré compte 564 arêtes et zéro avertissement. Ses limites explicites
restent présentes.

Entrées cl100k_base pour un passage, 12 questions par ligne. La dernière
colonne compte les couples question–ligne du barème qui ont au moins
une arête localisée dans le même fichier à la même ligne.

| Application | Strate | RTL seul | + index | + index et graphe | Arêtes par bloc de quatre bases | Repères retrouvés |
|---|---|---:|---:|---:|---:|---:|
| Documentation | CSR | 7 256 | 16 604 | 23 558 | 30 | 26/66 |
| Documentation | Hors CSR | 7 768 | 17 098 | 26 746 | 56 | 30/66 |
| Diagnostic | CSR | 9 036 | 28 704 | 44 046 | 100 | 74/86 |
| Diagnostic | Hors CSR | 9 692 | 34 652 | 53 186 | 128 | 76/108 |
| Modification | CSR | 10 248 | 21 186 | 39 042 | 134 | 54/84 |
| Modification | Hors CSR | 10 162 | 20 422 | 36 652 | 116 | 56/94 |
| **Ensemble** | | **54 162** | **138 666** | **223 230** | **564** | **316/504** |

L'index porte le volume à 2,56 fois celui du RTL seul. L'ensemble
index et graphe le porte à 4,12 fois. Chacun des 216 messages tient
entièrement aux trois plafonds. Le RTL numéroté reste consultable pour les
188 repères sans arête au même endroit. Une déclaration ou une garde peut
être utile sans coïncider avec une arête. Les 316 coïncidences ne valident
ni la relation voulue ni l'explication d'un modèle.

**Anomalie de mesure conservée.** Le premier compteur cumulait sous la
même clé le nombre d'arêtes et les tokens du troisième bras. Les 223 794
unités initiales comprenaient 564 arêtes ajoutées une fois par base.
Séparation des compteurs et test de régression. Le [second lecteur](../scripts/lot7_audit.py)
reconstruit les messages, décode le JSON, recompte les tokens, en vérifie
la réversibilité et recalcule chaque cellule, les seuils et les repères.
Il partage le moteur d'analyse, le format demandé et le tokenizer.
Empreinte commune avant et après correction, SHA-256 du nonce privé suivi
de la liste JSON canonique triée des SHA-256 des 216 messages
`48f21113db91801a574c9645d8b7a88090566abe8e59db88c227634883ebe974`.

Sur la copie originale puis sur une restauration séparée de la sauvegarde,
préparation des 24 couples index–graphe en 284 et 271 ms, rendu des
216 requêtes par le second lecteur en 15,0 et 15,7 ms, lecture JSON
en 14,9 et 15,2 ms. Mesures locales isolées, hors installation, jetons,
création de la réserve, contrôle de processus et inférence. Les deux
exécutions natives complètes des simulateurs et de SAT concordent avec
le reçu, y compris les avertissements. La sauvegarde et sa restauration
sont sur le même hôte privé. Une copie durable hors de cet hôte reste à sécuriser.

### Livraison et notation

Le [lecteur privé](../scripts/lot7_isolate.py) authentifie le contenu
une seule fois et utilise les octets vérifiés. Pour chaque message, un
processus Python sans environnement hérité, dans un dossier vide, a relu
les champs admissibles et renvoyé la même empreinte. Cette séparation
de flux ne confine pas le système de fichiers ni le réseau. Un futur
candidat doit rester hors de cet hôte, sans accès au lecteur, aux résultats
ou aux processus de correction.

Les 72 références passent au statut de revue. Les quatre contrôles par
question distinguent réponse absente, schéma invalide, citation manquante
et trace fausse ou certitude injustifiée. Un flux vide était initialement
classé invalide en ligne de commande. Il est désormais traité comme absent.
Le succès strict reste inconnu dans les deux cas. Un texte de modification
non vide reste à revoir même avec la bonne trace. Ne jamais le lancer dans
le lecteur. Une copie indépendante confinée, une revue des citations,
du raisonnement et des modifications, et la validation de la tâche de
documentation longue restent nécessaires avant toute conclusion applicative.

### Coût et condition de passage

À trois bras et deux passages, compter **432 requêtes et 832 116 tokens
d'entrée** par modèle si le message commun est réutilisé pour les deux
contrastes. Deux contrastes exécutés séparément dupliqueraient les
138 666 tokens d'index par passage. Figer ce choix avant campagne.
Ajouter les enveloppes du fournisseur, les outils, les sorties et les
coûts de préparation. Pour un plafond de sortie de S tokens, provisionner
au plus 432 × S tokens de sortie dans le premier scénario sans reprise,
en tenant compte du raisonnement facturé. Recompter avec le tokenizer
et les tarifs réels. Aucun modèle, prix, succès, coût de sortie ou gain
de performance n’est établi. Zéro appel et zéro dépense.

La réserve est synthétique et de taille limitée. Elle ne contient aucune
tâche longue sur un grand processeur industriel. Documenter le transfert
sur une nouvelle population avant toute généralisation. La campagne
reste bloquée par la revue indépendante, l'isolation effective, le gel
des modèles, des prix, des plafonds et l'autorisation budgétaire.
Conserver les trois classes de la directive #304 et la règle du lot 6.
Aucune sélection adaptative avant O8-J.

## Reproduction

En public, vérifier le verrou, les deux engagements et les cas fictifs.
Les vérifications publiques ne démontrent pas les résultats privés.

```bash
python scripts/rtlprep_env.py --verify-lock
python -B -m scripts.lot7_reserve
python -m pytest -q tests/test_lot7_reserve.py
```

Sur l'hôte d'évaluation privé exclusivement, reprendre les outils épinglés
des lots 5 et 6, K leur archive js-tiktoken, P les cinq archives natives
extraites, R et C les deux racines RTL. OLD et H désignent les réserves
7E et H. VAULT est une copie de confiance déjà restaurée. Les références
Git visibles influencent le nombre d'objets comparés. Archiver toute
différence. Ne lancer le banc privé qu'après contrôle du reçu, depuis une
copie immuable autorisée dans un environnement isolé sans secrets.

```bash
set -eu
umask 077
OUT=$(mktemp -d)
python -B -m scripts.lot7_reserve --private "$VAULT"
timeout 120 python -B -m scripts.lot7_overlap "$VAULT" "$OLD" "$H" "$P" "$R" "$C" >"$OUT/screen.json"
cmp "$VAULT/screen.json" "$OUT/screen.json"
timeout 2400 python -B "$VAULT/replay.py" "$OUT/run"
python -B -m scripts.lot7_results "$VAULT" "$OUT/run"
timeout 110 python -B -m scripts.lot7_dry "$VAULT" "$K" "$OUT" >"$OUT/dry.json"
timeout 90 python -B -m scripts.lot7_audit "$VAULT" "$K" "$OUT" "$OUT/dry.json"
```

Ne pas télécharger les sources, corrigés, tâches ou résultats par question
dans les artefacts CI. La comparaison de traces a lieu hors de GitHub.
