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
