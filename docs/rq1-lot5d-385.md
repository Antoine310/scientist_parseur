# Lot 5D — Consolidation avant mesure de fidélité

## #385 — Oracle des connexions

Repartir des 444 refus RV64 et 17 CV32E40P de #382. Le sondage RV64
donne 191 divergences de type (147 entrées, 44 sorties), 39 littéraux '0,
16 littéraux '1 et 88 sorties sans expression. Pour les premières exiger
l'équivalence Slang des types empaquetés, taille, signe et nombre d'états
identiques. Vérifier la largeur formelle contre la hiérarchie et chaque
sélection par énumération #382. Tester le transfert sur un exemple déclaré
à la main, à dimensions inversées. Vérifier l'expansion des littéraux
contre le token initial et la valeur élaborée sur toute la largeur.
Conserver les sorties sans expression sans leur attribuer de valeur.

L'archive rtlprep-rq-native-residual est une vue distincte, jointe par
configuration, population #379, instance et ordinal. Relancer
scripts.check_rq_native_residual sur les dossiers #257, #379, #380 et #382
puis une sortie neuve. RV64 conserve 3664 liaisons strictes, auxquelles
s'ajoutent 191 correspondances de positions LSB (sans équivalence des
noms de champs), 55 constantes, 88 sorties sans expression et 110 refus.
CV32E40P conserve 765 strictes, cinq sorties sans expression et 12 refus.

Simulation locale Verilator 5.040 --binary --timing sur le module top de
tests/test_native_port_residual.py. Piloter a de 0 à 255, attendre une
unité à chaque pas et comparer b à ~a[5:2]. Les 256 cas passent. Portée
binaire de la fixture uniquement, sans validation de X/Z ou du CPU.

## #386 — Oracle des types de packages

Le sondage indépendant des cibles typedef de #384 relève 72 alias RV64,
dont deux unions non étiquetées. Il retrouve 39 chemins vers un alias
(36 paires distinctes) et deux chemins pour les 12 alias CV32E40P. Ne pas
compter deux fois une déclaration déjà atteinte. Vérifier les largeurs
par produit des dimensions et somme des champs, les positions MSB en
ordre de déclaration et le recouvrement exact des variantes d'union.
Tester une chaîne inter-package dont la cible n'est pas directement utilisée.

Exécuter scripts.check_rq_native_types avec les manifestes, les racines
CV32E40P et CVA6, les références #379 et #384 puis une sortie neuve.
rtlprep-rq-native-types enregistre les cibles empaquetées, les bornes,
les champs en ordre de déclaration et leurs décalages depuis le LSB.
Les 441 champs RV64 et 21 champs CV32E40P ont été confrontés aux tokens
des sources épinglées. Confirmation des nombres attendus sans nouvelle
déclaration sur ces deux configurations. Les dépendances des expressions
de dimensions, les valeurs des énumérations et les types non empaquetés
restent hors de cette fermeture limitée. Les unions décrivent des vues
superposées, sans hypothèse sur le champ utilisé.
