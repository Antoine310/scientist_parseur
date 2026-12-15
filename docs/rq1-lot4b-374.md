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
