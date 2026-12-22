# O8-G22–G31 — Hiérarchie active et sémantique locale

Protocole avant mesure. Conserver R1c et son échec FPU, les populations
historiques, les dettes A–K, la réserve H et la décision différée RQ4.

| PR | Contrat à vérifier |
|---|---|
| 506 | Extraire les blocs nommés englobants et les conditions physiques. Ne pas déduire leur activité. |
| 507 | Relier chemins actifs et paramètres effectifs dans les deux profils F9, avec l'oracle des chemins. |
| 508 | Éprouver les indices de génération et les sélections par paramètre sur un petit banc à deux configurations. |
| 509 | Désambiguïser une occurrence par chemin, configuration et site, refuser les identités équivoques. |
| 510 | Rejouer les six remontées avec un témoin syntaxique distinct contraint par les blocs nommés. |
| 511 | Restituer les gardes et écritures du banc relay épinglé à partir des faits Q7. |
| 512 | Vérifier les priorités locales, les recouvrements et les chemins sans écriture. |
| 513 | Composer un front avec lectures avant mise à jour et stabilisation après mise à jour. |
| 514 | Confronter les transitions aux traces de simulation. |
| 515 | Mesurer par interventions appariées les influences locales et leurs limites temporelles. |

Les deux lots sont des expériences de développement publiques. Préserver
inconnues et refus, distinguer intervention sur banc, trace, propriété
structurelle et preuve formelle. Aucun essai LLM ni routage automatique.

## #506 · O8-G22 — Localiser les portées nommées sur le RTL physique

Base #505 f765029633dbd25ec4046ff346b95e809c499141. Quatre ancres physiques vérifiées dont les deux branches de selector et les deux blocs FPU. Un en-tête lexical ne détermine pas une branche active.

Validation locale, actionlint et pytest (4762 passed, 10 skipped in 17.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Relier les paramètres effectifs aux chemins actifs.

## #507 · O8-G23 — Lier les valeurs effectives aux deux configurations F9

Base #506 b4891b5ca0072e46a2aca284e76f317b1bfd0ade. 28 occurrences d’instances et 16 paramètres intégraux hors paramètres locaux. Valeurs, largeurs, signe et chemins comparés aux attentes. Colonne macro indisponible conservée nulle. Deux erreurs de développement liées aux accesseurs pyslang corrigées avant validation.

Validation locale, actionlint et pytest (4763 passed, 10 skipped in 17.17s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Éprouver les tableaux générés et les noms répétés.

## #508 · O8-G24 — Qualifier les indices générés et les branches paramétrées

Base #507 4affc4bb1172df44104e8bf31f42a80bc043f5da. Deux configurations de deux banques à quatre indices. 16 feuilles actives pour deux sites physiques. Diagnostic SignCompare corrigé dans le banc synthétique avant validation par conversion explicite du bit de choix. Aucun RTL officiel modifié.

Validation locale, actionlint et pytest (4764 passed, 10 skipped in 18.84s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Distinguer chemin, site physique partagé et configuration.

## #509 · O8-G25 — Refuser les identités ambiguës et les profils étrangers

Base #508 1be10480c1e685e99f44bdc5fa69ac3f2f6cee36. 24 occurrences sur 50 ont un site partagé. Le chemin exact dans le profil vérifié distingue les 50 occurrences. Les colonnes manquantes ne sont pas inventées.

Validation locale, actionlint et pytest (4765 passed, 10 skipped in 19.41s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Rejouer les remontées par port avec prise en compte des blocs nommés.

## #510 · O8-G26 — Réévaluer le témoin syntaxique sur les six parcours CPU

Base #509 6e9d1c0f7db6894e2e5040a317c9a21819e15be4. R1d retrouve les 15 lignes. La FPU passe de 130 tokens incomplets à 215 avec les en-têtes des deux blocs nommés. Le chemin complet est fourni. Aucune activité déduite du nom, aucun avantage LLM établi.

Validation locale, actionlint et pytest (4766 passed, 10 skipped in 19.34s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Extraire les décisions locales du banc relay.

## Contrat relay avant implémentation

Circuit Q7 inchangé, domaine binaire. Les lignes 3 et 4 écrivent le
registre de capture sur front montant. Si les deux conditions sont
vraies, la remise à zéro l'emporte. La ligne 17 publie la transformation
de l'ancienne capture lorsque fire est vrai. Le signal combinatoire après
stabilisation dépend de la nouvelle capture. L'absence d'écriture sur un
chemin local ne permet de conserver la valeur que dans ce banc à écrivain
unique contrôlé. Pas de X/Z, délais arbitraires, initialisation implicite,
CDC ou preuve processeur.

Dénominateur fixé pour les simulations et le modèle. Parcourir les 16
valeurs de u, les 16 valeurs du registre publié, les 16 données et les 16
combinaisons de wipe, load, neg et fire, soit 65 536 transitions. Préparer
chaque état par deux fronts réels, vérifier avant et après le front étudié.
Comparer à une table indépendante et à Verilator 5.040. Interventions sur
chaque bit d'entrée à état constant, puis front de lecture commun explicite.

## #511 · O8-G27 — Extraire les décisions de front et leur provenance Q7

Base #510 cbb7674ca4a3fd117910c9f12d78997ce31832ba. Deux processus synchrones, trois écritures non bloquantes, douze liaisons et deux alternatives combinatoires sur relay. Aucun maintien déduit de ces seuls faits.

Validation locale, actionlint et pytest (4767 passed, 10 skipped in 20.72s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Vérifier la partition binaire et les priorités locales.

## #512 · O8-G28 — Vérifier la partition des gardes et les priorités locales

Base #511 3856273a14882c5050aa13b60bccddbc4d259b76. Quatre combinaisons de capture et deux de publication. Les deux écritures simultanément activées dans la capture sont ordonnées aux lignes 3 et 4. Le cas vide reste explicite.

Validation locale, actionlint et pytest (4770 passed, 10 skipped in 20.06s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Composer les deux registres sur un front et vérifier le domaine binaire.

## #513 · O8-G29 — Composer les lectures avant front et la stabilisation de relay

Base #512 a0c63703e23207cbf1b62dab48f9f91e396d4327. 65 536 transitions binaires du modèle confrontées à une table indépendante. La publication lit la capture précédente. Transformateur combinatoire spécialisé au banc vérifié, aucune généralisation X/Z.

Validation locale, actionlint et pytest (4771 passed, 10 skipped in 20.64s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Exécuter les mêmes transitions sur le RTL épinglé.

## #514 · O8-G30 — Confronter les 65 536 transitions au RTL simulé

Base #513 6ee10552e261fe12a153b93703328938184662d0. Verilator 5.040, deux fronts de préparation contrôlés puis un front testé par cas. Les 196 608 valeurs observées concordent avec le modèle et la table. Banc binaire sans X/Z, aucune induction ni preuve CPU.

Validation locale, actionlint et pytest (4772 passed, 10 skipped in 20.44s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Comparer les interventions unitaires immédiates et différées.

## Résultats et reprise

Le témoin R1d ajoute à R1c une vérification des blocs nommés englobants
et livre leurs en-têtes. Sur le chemin public de la FPU, les deux noms
fpu_gen concordent avec les blocs aux lignes 48 et 458. Les lignes de
raccordement 551, 476 et 1008 sont retrouvées pour 215 tokens. Sur les
cinq autres cas le message est inchangé. Le chemin complet reste donné.
Ni évaluation générale des expressions generate ni résolution de macros
ou de tableaux par ce témoin. La qualification des valeurs intégrales
par pyslang porte sur deux petits ensembles de sources de confiance
fermés et sans diagnostic. Les valeurs sont effectives par instance,
les coordonnées référencent les déclarations. Aucun calcul de la chaîne
de substitution ni récupération générale des paramètres de type.

Pour relay, les indices de la trace sont les mots binaires de 16 bits
u précédent, résultat précédent, data (4 bits chacun), wipe, load, neg,
fire (du poids fort au poids faible). Chaque entrée livre trois octets
u, v, résultat après stabilisation. La remise à zéro gagne sur le
chargement simultané. La publication sur ce front dépend de la capture
précédente. Le second front est une composition de lignes observées,
avec fire seul à 1 et data à 0. Il ne s'agit pas d'une nouvelle trace
continue. Le banc épinglé contient exactement ces deux registres.

| Bit modifié seul | u | v | résultat | résultat au front de lecture composé |
|---|---:|---:|---:|---:|
| fire | 0 | 0 | 30720 | 0 |
| neg | 0 | 30720 | 14336 | 0 |
| load | 15360 | 15360 | 0 | 15360 |
| wipe | 30720 | 30720 | 0 | 30720 |
| chacun des quatre bits data | 8192 | 8192 | 0 | 8192 |

Chaque ligne correspond à 32768 paires par bit, avec les autres entrées
et l'état initial constants. Par exemple, changer un bit data ne modifie
u que pour load actif et wipe inactif, soit un quart des paires. Pour neg,
le complément et l'incrément coïncident sur 7 et 15. Le résultat ne change
que pour fire actif et 14 anciennes valeurs sur 16. Ces fréquences portent
sur le domaine exhaustif uniforme et ne sont pas des probabilités en usage.

Reproduire dans le bloc Compare experimental port representations offline
du workflow cva6-compressed-decoder. Les reçus scope-* et relay-* sont
archivés avec les vues historiques. Pour la suite, isoler une réserve
d'évaluation avec circuits et questions distincts, chiffrer construction,
consultation et réponses avant toute campagne. Conserver la distinction
entre consultation, exécution et justification causale.

## #515 · O8-G31 — Qualifier les effets immédiats et différés à état fixé

Base #514 2734acc1e0ea1b702f2759480ec9b89ee7665257. 262 144 paires sur huit bits. Pour chaque bit de donnée le registre de sortie change sur zéro paire au front courant et 8 192 sur 32 768 au front de lecture composé. Domaine binaire du banc relay uniquement.

Validation locale, actionlint et pytest (4773 passed, 10 skipped in 17.63s). CI et archives à vérifier sur le SHA publié. Voir le certificat GitHub pour les résultats définitifs. Sans inférence ni fusion.

Suite prévue — Constituer la réserve indépendante et mesurer les coûts complets avant inférence.
