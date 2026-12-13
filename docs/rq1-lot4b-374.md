# RQ1 — Audit des champs du cœur entier

## 4A — Espace temporaire

Après arrêt des compilations, suppression ciblée de 24 en-têtes GCC
précompilés Verilator (2 458 541 484 octets) dans les anciens modèles
d'audit, après contrôle de la signature gpch, du Makefile et de l'en-tête
généré. Aucun ZIP supprimé. Pour les prochains builds utiliser un répertoire
temporaire dédié, exporter les preuves avant fermeture et réserver les
répertoires persistants aux sources, environnements, rapports et reçus.

## 4B — Contrat préalable

Dénominateur immuable de la #373, SHA-256 des identifiants triés
`9dbf188c0677500ec80689acb34f997b3ca20b23975de8d7614c33d104866b4e`.
21 familles, 15 617 sites. Décompte indépendant sur l'AST archivé avant
comparaison. Parmi eux 5 252 conversions, 4 019 opérateurs binaires,
1 834 sélections élémentaires, 820 plages, 665 if, 132 case, 127 processus,
120 événements. Les 20 cibles MemberAccess qui arrêtent le comparateur RHS
historique doivent laisser un refus explicite.

Comparer les arbres ordonnés de droite et de cible, les copies de gardes
par position lexicale, les processus et les événements. Vérifier les
locateurs, les noms et le lien exact au signal quand résolu. Chaque copie
manquante ou non qualifiée interdit un accord complet sur le site.
Les types des conversions et les modes de plage manquent dans ces arbres.
Aucune promotion historique. Une absence de témoin n'établit aucune perte
dans les autres vues. Vérifier séparément le fichier et la ligne de chaque
ancre contre le manifeste. Une ligne ne restitue pas une expression entière.

## Résultat #374

Sur les champs comparés, 1 506 accords, 10 662 partiels, 3 divergences et
3 446 sans comparaison. Les métadonnées des processus et événements sont
contrôlées par les comparateurs historiques, indépendamment de la résolution
de la cible. Les états partiels comprennent les copies manquantes. Les
20 refus MemberAccess et les 8 écritures omises restent identifiables.
Les 15 617 ancres de ligne ont une empreinte vérifiée.

Les trois divergences concernent 58 copies de gardes case dans le décodeur
(lignes 1660 et 2788) et les registres CSR (460). La limite MAX_GUARDS
conserve 16 étiquettes pour des listes de 20 à 92. La comparaison du
sélecteur et du préfixe reste partielle. Conserver cette dette pour 4C.
Les statuts concernent la vue expressions et ses métadonnées, sans inférence
sur la fidélité totale des opérations ou les autres représentations.
Rejouer scripts.check_rq_core_fields sur le dossier slang de #373, le
checkout officiel et une sortie neuve. L'archive fields.json lie les
pointeurs à la population et à l'AST de la même exécution.

## #375 — Oracle préalable pour les axes complémentaires

Conserver sans changement chaque verdict #374. Mesurer séparément la
récupération du fragment source et les faits locaux dérivables de l'AST.
Les nœuds sans borne de fin restent à la ligne seule. Si les deux bornes
sont disponibles, vérifier fichier, ligne, colonne de départ et fin exclusive
contre les octets du fichier épinglé. Une conversion implicite peut partager
le fragment de son opérande. Aucune bijection avec les jetons.

Contrôle préalable par lecture de l'AST brut. 820 plages Simple, 3 605
conversions et 2 106 opérations binaires avec balise constante. Les 214
branches generate comprennent 178 IfTrue et 36 IfFalse. Un champ constant
seul ne suffit pas à valider un calcul. Contrôler séparément le sens des
indices, le signe et la largeur des extensions sur des vecteurs artificiels.
Conserver les refus et les sites dynamiques. Un fait recalculé ne comble
pas rétroactivement une lacune de la vue livrée.

Les 27 tableaux generate ont 543 itérations non évaluées. Pour le registre
entier, les lignes 103 et 127 de cv32e40p_register_file_ff.sv commencent
respectivement à 0 et à 1. Le genvar est déclaré en amont. Vérifier la
suite des paramètres implicites contre l'initialisation et le pas unitaire,
sans attribuer le symbole du contrôle à une déclaration de même nom.
Ne pas conclure sur la borne d'arrêt à partir de la seule liste observée.

Dernière déclaration sans fragment ni fait parmi les sites sans comparaison,
Pmp_t dans cv32e40p_cs_registers.sv lignes 184–188. Oracle du type packed
ordonné, 16 × 32, 4 × 32 et 16 × 8, soit 768 bits. Offsets LSB attendus
256, 128 et 0. Le calcul du type ne prouve aucune activation du PMP.

## Résultat #375

Dans local.json, 13 970 extraits à bornes explicites (lignes jointes par LF)
et 8 498 faits locaux se recouvrent. Les 7 119 refus de fait local sont
conservés. Parmi les 3 446 sites sans comparaison dans #374, 2 354 ont un
fait local, dont 869 avec extrait. Les 1 092 autres ont un extrait seul.
Les 1 647 sites sans extrait gardent leur ancre de ligne. Une ancre seule
peut désigner une déclaration, un événement ou une construction multiligne.
Ces résultats ne mesurent pas la capacité d'un agent à retrouver le code.

Les faits comprennent 4 739 cartes de positions binaires sans X/Z, 1 254
positions d'éléments, 724 plages, 676 valeurs élaborées, 296 expressions
recalculées sur le domaine borné du moteur #368, 214 branches, 27 séquences
avec 543 itérations, 24 déclarations genvar et un type packed. Les genvar
ne sont pas liés implicitement aux symboles de contrôle. Les références sans
type explicite sont refusées avant calcul. Les 32 extensions ambiguës
restent refusées. Aucune conclusion temporelle. Rejouer scripts.check_rq_core_local
avec le dossier slang, fields.json, le checkout et une nouvelle sortie.
