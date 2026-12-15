# Lots 6L à 6O — Provenance et acquisition du contexte

## 6L — Oracle des membres

Figer les 1896 refus RV64 de #395. Sur 1783 visites sans syntaxe attachée,
la borne exclusive de MemberAccess précède souvent une sélection ou un
autre champ. Exiger que le dernier token se termine exactement là, soit
précédé d'un point et porte le nom de l'objet Field effectivement présent
dans le type du récepteur. Contrôler le nom complet dans la déclaration,
et conserver séparément définition et expansion pour les macros. Refuser
les noms partiels, les mauvaises bornes et les changements de population.
Ne déduire aucune valeur ni couverture globale de ces liens nominaux.

Exécuter scripts.check_rq_native_members avec les manifestes, les racines
CV32E40P et CVA6, les rapports #379 et #395 puis une sortie neuve.
rtlprep-rq-native-members conserve les 1896 ordinaux RV64, dont 1773
déclarations physiques directes et 123 avec origine de macro. Les 8368
liens précédents restent distincts. Aucun résidu CV32E40P. Le frontend
fournit les identités de symboles et les origines de macro. Le contrôle
lexical ne valide pas toute l'expansion ni le type du récepteur.

## 6M — Oracle de substitution

Sur les 140 en-têtes #397, #393 donne 278 affectations, toutes refusées
pour bornes non physiques par #391. À partir du texte physique de la
définition (depuis always_ff) et de l'appel, substituer les paramètres
positionnels et les seuls défauts de signal déjà justifiés. Exiger une
égalité token par token avec la syntaxe développée, puis contrôler pour
chaque affectation son ordre et ses deux opérandes autour de <=.
Refuser les directives dans le corps, concaténations de tokens et
substitutions non prises en charge. La séquence reconstruite n'est pas
une plage physique contiguë.

Exécuter scripts.check_rq_native_bodies avec les manifestes, les deux
racines, le parent des rapports #379, #391, #393, #397 et une sortie
neuve. L'archive rtlprep-rq-native-bodies conserve les tokens développés
et les intervalles [début, fin exclue] des affectations. 140/140 corps
RV64 concordent ainsi que 278/278 écritures non bloquantes, hors de
la vue physique stricte. CV32E40P n'a aucun candidat. Le contrat porte
sur la portion depuis always_ff, pas sur les directives précédentes
ni la sémantique du préprocesseur général. Pas de preuve d'exécution.

## 6N — Contrat de récupération

Exposer un instantané autonome par configuration, scellé par SHA-256
externe au lancement. Inventorier tous les accès membres et affectations
par instance et ordinal, refus compris. Conserver les deux opérandes
comme listes de tokens, pas comme expressions réinterprétées. Vérifier
sur stdio MCP officiel la restitution exhaustive par pages, la recherche
unitaire et les refus. Ne permettre aucun chemin de fichier en requête.

Exécuter scripts.check_rq_native_delivery avec les deux racines, le parent
des rapports #379, #391, #395, #399 et #400, puis une sortie neuve. Utiliser
le fichier de rtlprep-rq-native-delivery et le SHA-256 de confiance du
rejeu certifié. Par exemple pour RV64, depuis le dossier extrait :

```sh
python -m rtlprep mcp --native-snapshot cva6-rv64.json 7ddd209a8ba4ed6cbdbd1bef727757002f71b3a12966be49cd095f589ba76ce0
```

rtl_native_sites attend family (assignment ou member_access), offset et
limit (1 à 64), ou instance et slot ensemble. Le serveur isolé ne lit
pas de RTL et ne lance pas d'EDA. La table files résout les coordonnées
[fichier, ligne, colonne]. Les statuts physical et expanded distinguent
les écritures. field et macro_field distinguent les origines de déclaration.
Un résultat vide ne démontre aucune absence dans le matériel.
Réponses structurées bornées à 256 Kio hors enveloppe MCP.

Les 67 pages CV32E40P et 502 pages RV64 restituent respectivement 4211
et 32035 visites, dont 369 et 1849 refus. Les requêtes unitaires de bord,
l'instance inexistante et la limite excessive sont vérifiées séparément.
La restitution intégrale d'un instantané n'établit pas sa complétude
matérielle, ni la capacité d'un agent à découvrir le bon ordinal.
