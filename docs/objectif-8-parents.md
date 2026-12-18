# O8-F/G · Recherche des parents directs

## Protocole gelé avant interrogation

1. F3 · Banc original de développement, huit fichiers SystemVerilog, un
   module par fichier, deux valeurs du paramètre TAG de fabric. Même copie
   matérialisée pour tous les bras. Ni processeur ni réserve finale.
2. F4 · Pour chacun des huit types, demander les types parents directs
   distincts. Figer les sites manuellement et vérifier la hiérarchie active
   via un autre élaborateur. Deux oracles séparés, toutes les branches
   syntaxiques après développement des macros et instances actives. Les
   deux profils partagent les mêmes sites textuels, sans indépendance.
3. F5 · Livrer tout le RTL puis seulement les fichiers contenant le mot
   exact. Pour le témoin lexical, un fichier candidat par module, exclure
   la définition propre sur ce banc sans récursion. Garder commentaires
   et chaînes. Le texte brut est un témoin de contexte sans prédiction.
4. F6 · RTLPrep instances_of et hdl-kgraph who_instantiates sur les mêmes
   octets. Conserver réponses natives et projection des noms distincts,
   rejeter troncature et dérive. Un résultat vide est une observation
   de recherche, jamais une preuve d'absence. Révision externe de F1.
5. F7 · Pour chaque oracle, publier intersections, omissions, ajouts et
   égalités par question. Séparer six cibles stables et deux sensibles à
   la configuration. Mesurer cl100k_base sur requête commune, réponses
   natives et projections. Compter la construction séparément, trois
   essais par profil dans des dossiers neufs, ordre alterné. Garder
   les écarts de périmètre et tous les résultats défavorables.

Aucune génération, aucun diagnostic fonctionnel. Budget de collecte de 500
lignes pour le graphe externe, 50 pour RTLPrep, au-delà des sites du banc.
Le coût des projections exclut le travail du client pour les produire.

## #474 · O8-F3 — Figer le corpus commun de recherche structurelle

Base #473 23256ab55613a173433dc57ce6af7ebd510995f9. Huit fichiers, deux configurations. Seul le défaut TAG du sommet change. Premier lancement local sans le chemin Python épinglé écarté pour collecte réduite, puis réexécution complète. Ce banc original est public et distinct de la future réserve.

Validation locale, actionlint et pytest (4686 passed, 10 skipped in 16.31s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Figer les deux oracles et vérifier les instances actives indépendamment.

### Dénominateurs avant mesure

Les 12 sites donnent 10 couples syntaxiques distincts. Deux sites de
pair_lane dans fabric et deux de bit_cell dans pair_lane ne comptent
chacun que pour un couple. Une branche de selector disparaît selon TAG.
La première assertion de développement attribuait 10 couples au profil
actif. Le recomptage des sites et le parcours indépendant des scopes VVP
fixent 9 couples actifs par profil avant toute interrogation des moteurs.
Chaque hiérarchie active compte 14 modules avec la racine. Icarus Verilog
14.0 (s20260301-1164-g0b15315c1-dirty) vérifié localement avec
python -m scripts.parent_oracles. La CI conserve les oracles et teste le
lecteur de scopes. Aucun événement simulé.

## #475 · O8-F4 — Figer les parents syntaxiques et les hiérarchies actives

Base #474 1aa03d129d5dae63ebbdb5e424cdd1381212e507. Contrôle local par Icarus des 14 chemins et 9 couples actifs par profil. Les 10 couples syntaxiques distincts incluent les deux branches. Une erreur de décompte initiale a été corrigée et documentée avant mesure des moteurs.

Validation locale, actionlint et pytest (4688 passed, 10 skipped in 16.41s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Construire les deux témoins textuels et compter les tokens.

## #476 · O8-F5 — Comparer la livraison du RTL complet et du contexte lexical

Base #475 e55d54fb71b8dd56e9cb2a1d0fa9f78d870ad067. Par profil, 93 tokens de requêtes communes, 3824 tokens de réponses brutes ou 1641 de fichiers filtrés. Les commentaires et les chaînes restent visibles, le RTL brut ne produit aucun verdict automatique.

Validation locale, actionlint et pytest (4690 passed, 10 skipped in 15.25s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Exécuter les deux index sur les mêmes octets et conserver leurs réponses.

### Reproduction F6

Réutiliser la révision [hdl-kgraph de F1](objectif-8-index-comparaisons.md)
et Python 3.11. Le workflow cva6-compressed-decoder vérifie le commit, le
verrou et les empreintes des roues, installe celles-ci dans un dossier
séparé et exécute le logiciel tiers dans un processus sans les variables
de session. Figer slang 12.1.0, les rangs et tiktoken comme pour D4.
La commande suivante prend les chemins des rangs, du dépôt tiers et des roues.

    python -m scripts.check_parent_panel "$RANKS" "$KGRAPH" "$LIB"

Chaque lancement écrit les huit fichiers dans un dossier neuf. RTLPrep
reçoit aussi le manifeste de compilation. Sa commande index est chronométrée
jusqu'à la sortie. Le processus tiers exécute run_build avec ses options
par défaut, puis un autre processus interroge la base. Les deux durées
incluent le démarrage, excluent la copie du corpus et la requête.
Les produits bâtis et leurs périmètres diffèrent. Comparer les coûts
observés sans les extrapoler aux grands processeurs.

Les chemins absolus participent à source_fingerprint et indirectement
à snapshot_sha256. Conserver les deux champs natifs de chaque exécution.
Les comparer à l'intérieur de chaque instantané, puis vérifier les autres
champs entre exécutions, avec le manifeste commun. Ne pas réutiliser ces
références d'un répertoire à l'autre. Le site macro_lane.hidden conserve
la ligne 3, avec colonne inconnue dans la réponse RTLPrep.

## #477 · O8-F6 — Interroger les deux moteurs sur les mêmes profils

Base #476 1f96fcf013a98935206b639c4c608a89e5f29ef3. 16 requêtes par moteur. RTLPrep concorde avec les parents actifs, hdl-kgraph avec les parents syntaxiques sur les deux profils. La macro conserve une colonne inconnue chez RTLPrep. Les réponses natives et les identités locales restent archivées.

Validation locale, actionlint et pytest (4692 passed, 10 skipped in 15.78s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Compter omissions, ajouts, coûts natifs et projections sur trois constructions.

### F7 · Résultats locaux sur le panel de développement

Sommes sur huit questions par profil, 16 observations corrélées. Les
ajouts et omissions portent sur les couples de types distincts. La colonne
exacte compte les questions dont les ensembles coïncident, vides inclus.

| Bras | Actif exact | Actif commun / omis / ajouté | Syntaxe exacte | Syntaxe commun / omis / ajouté |
|---|---:|---:|---:|---:|
| Lexical | 8/16 | 18 / 0 / 10 | 8/16 | 20 / 0 / 8 |
| RTLPrep | 16/16 | 18 / 0 / 0 | 14/16 | 18 / 2 / 0 |
| hdl-kgraph | 14/16 | 18 / 0 / 2 | 16/16 | 20 / 0 / 0 |

Sur les douze observations stables, les deux moteurs donnent douze
ensembles exacts contre huit pour la recherche lexicale. Chaque profil
comporte un couple de selector inactif. Les deux moteurs répondent à des
questions différentes sur ces branches. Le témoin lexical inclut des
mentions dans un commentaire et une chaîne. Le RTL complet reste disponible
comme contexte et ne reçoit aucune note de réponse.

| Bras | TAG | Requêtes | Réponses natives | Total natif | Total noms seuls | Construction médiane (ms) |
|---|---|---:|---:|---:|---:|---:|
| RTL complet | 0 et 1 séparément | 93 | 3824 | 3917 | sans objet | sans index |
| Lexical | 0 et 1 séparément | 93 | 1641 | 1734 | 136 | sans index |
| RTLPrep | 0 | 93 | 2316 | 2409 | 122 | 86,60 |
| RTLPrep | 1 | 93 | 2283 | 2376 | 122 | 74,82 |
| hdl-kgraph | 0 | 93 | 729 | 822 | 124 | 270,83 |
| hdl-kgraph | 1 | 93 | 729 | 822 | 124 | 231,77 |

Médianes de trois constructions par moteur et par profil. Les empreintes
variables font fluctuer les totaux natifs RTLPrep entre 2393 et 2417 puis
2360 et 2424. La requête abstraite est identique, la réponse est le JSON
canonique de l'interface Python ou la carte fichier vers texte. Chaque
question repaie son contexte, sans cache ni message système. La projection
ne conserve ni occurrences répétées, ni coordonnées, ni confiance ou
identité d'instantané. Les deux tokens d'écart des projections ne fondent
aucune recommandation de modèle. Aucune conclusion de supériorité globale.

Rejouer les trois constructions avec la commande F6. L'archive
rtlprep-rq-o8-parents contient panel.json, dont les entrées trials et
metrics conservent les coûts et les ensembles par question. Pour la suite,
tester une vue compacte avec provenance et abstention explicite avant
transfert aux cœurs épinglés. Conserver un témoin lexical, les deux oracles
et une réserve indépendante exclue de cette mise au point.

## #478 · O8-F7 — Réconcilier la fidélité des parents et le coût de chaque livraison

Base #477 789df7eeb39cacd65c871636d7d2b8ccc5ee141f. Sur 16 observations corrélées, RTLPrep atteint 16 réponses exactes pour la hiérarchie active et hdl-kgraph 16 pour la syntaxe. Les réponses natives RTLPrep sont plus coûteuses. Trois constructions par moteur et par profil, sans mesure du raisonnement LLM.

Validation locale, actionlint et pytest (4693 passed, 10 skipped in 14.37s). CI et archives à contrôler sur le SHA publié. Voir le commentaire de certification pour le bilan définitif. Aucune inférence ni fusion.

Suite prévue — Transférer le protocole aux deux processeurs et conserver la provenance dans une vue compacte.
