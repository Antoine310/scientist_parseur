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
