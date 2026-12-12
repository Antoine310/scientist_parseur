# Transfert des chemins locaux après #317

Base 4e18ffe40684591150c115aca94c089c7108e905. Axes A/B/C/D/F/G/H/K.
Budget de l'inventaire v1, mêmes 50 jobs. OpenTitan fc1fb41c808f8d22a992c6e6240264126e4af788,
profils par défaut et SYNTHESIS de #296. Les deux IP sont désormais exposées
au développement. Ne plus les présenter comme tâches inédites pour ce modèle.
Les pilotes acquis restent inchangés.

1. Inventaire de référence des always_ff et écritures NBA par identité
   élaborée avant tout rapprochement avec le graphe. Dans prim_count,
   prim_flop:15 apparaît deux fois avec lignes 17,19 et prim_count:151 une
   fois avec lignes 153,155. Dans prim_packer, trois processus aux lignes
   89 (91,93,95), 213 (215,216,218,219,221,222), 234 (236,238).
   Attendre respectivement 3 et 4 cibles. Conserver le premier refus global
   du modèle #314 et les écarts locaux. Une cible vectorielle ou énumérée
   reste hors contrat. Refuser toute perte, addition ou duplication de site.
2. PR65-PATH-01. Isoler seulement les writers scalaires dont la provenance
   est complète. err_q sur prim_count est attendu seul. Une écriture rivale
   ou une cible ambiguë doit empêcher cette admission. Couper à err_d,
   sans prétendre reconstruire son calcul.
3. Gardes. Sur une fixture à deux processus indépendants, tester les 32
   combinaisons de q, a, b, c et d pour la loi q' = d si (a && !b) || c,
   sinon maintien. Refuser une expression inconnue et détecter une inversion.
4. PR31-EVENT-01. Sur prim_count, reset bas force zéro, sinon front montant
   copie err_d, sinon maintien. Tester les quatre couples (q,err_d) pour
   chaque transition isolée et refuser les changements simultanés.
   Confronter au RTL épinglé, en distinguant états atteints et hypothétiques.
5. MCP en lecture seule. Lier chaque résultat à sa configuration, source,
   domaine et limites. Refuser profil incompatible et reçu altéré.
   Aucun gain LLM déduit. Les dettes historiques restent ouvertes.

### Oracle de simulation du reset

16 trajectoires, toutes les paires (valeur chargée, pas) de deux bits.
Huit transitions par trajectoire. Désassertion, chargement, descente,
incrément saturé, assertion asynchrone horloge haute, descente,
montée sous reset, descente. Compteur attendu après incrément
min(3, valeur + pas). Relever err_d avant front et err_o stabilisé.
Sans injection de faute, une trace constamment nulle ne différencie
pas la copie d'une constante. La table de frontière reste distincte.
