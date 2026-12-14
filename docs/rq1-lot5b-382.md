# Lots 5B et 5C — Contrats natifs sur deux cœurs

## 5B — Oracle avant extension des ports

Figer les 4108 connexions #380, dont 3165 directes, et leurs ordinaux #379.
Parmi les refus, le parcours exploratoire des formes donne 362 accès par
élément (dont 21 non empaquetés), 193 plages, 100 champs. Ne jamais aplatir
les dimensions non empaquetées. Pour chaque chaîne, contrôler depuis la racine
les largeurs intermédiaires, reconstruire le décalage d'un champ en additionnant
les largeurs des champs suivants dans l'ordre de déclaration, et énumérer les
indices empaquetés du bord droit au bord gauche. Tester un exemple déclaré
à la main avec des champs asymétriques, un tableau ascendant et une sortie.
Une expression dynamique ou hiérarchique reste refusée. Aucun crédit de
propagation temporelle, de valeur ou de couverture historique.

### Reproduction #382

Exécuter scripts.check_rq_native_slices avec les répertoires #257, #379,
#380 puis une sortie neuve. L'archive rtlprep-rq-native-slices conserve
chaque refus initial, identifié par configuration, empreinte de population,
instance et ordinal. steps part du signal parent vers le port, offset est
la position LSB dans l'élément terminal du tableau, indépendamment du sens
du flux. La compatibilité exige isMatching de Slang.

RV64 gagne 349 éléments, 52 plages et 98 champs, soit 3664/4108 liaisons.
Sur les 655 candidats, 153 types non concordants, deux racines indirectes
et un indice non résolu restent refusés. Les 288 autres refus sont repris
sans changement. CV32E40P passe à 765/782. Chaque gain remplace un refus
de #380 dans cette vue uniquement.

## 5C — Oracle des indices #383

La population est exactement le sous-ensemble unresolved de #381. Parmi les
2949 sites RV64, le sondage relève 269 IntegerLiteral sans constante mise
en cache. Contrôler valeur brute, taille et signe avant tout crédit fixe.
Pour les autres, traiter l'indice élaboré comme entrée mathématique, jamais
comme valeur atteinte. Énumérer indépendamment chaque fenêtre contiguë
du domaine déclaré en partant du LSB, retrouver l'indice de base requis,
filtrer par représentabilité signée ou non puis comparer l'ensemble des
couples (indice, position) au contrat affine. Les cas X/Z et les fenêtres
partiellement hors plage ne donnent aucune position complète.

Exécuter scripts.check_rq_native_domains avec les manifestes, les deux racines
CV32E40P et CVA6, les répertoires #379, #381 puis une sortie neuve. L'archive
rtlprep-rq-native-domains donne pour chaque instance et ordinal soit le littéral
et sa position, soit un refus, soit une relation conditionnelle. Pour une valeur
binaire v de l'expression élaborée comprise entre low et high inclus, le bit
de poids faible de la fenêtre a pour position offset_at_low + (v-low) × scale.
La largeur de la fenêtre est size × stride. Aucune hypothèse de distribution
de v, d'atteignabilité ou de valeur au-delà du domaine.

RV64 gagne 204 positions fixes. 62 occurrences de 1 sur [0:0] et trois de 2
sur [1:0] restent refusées. Ces constats locaux ne démontrent aucun défaut
exécuté. 2680 relations conditionnelles restent séparées du crédit fixe.
CV32E40P gagne 110 positions fixes et 17 relations conditionnelles.
