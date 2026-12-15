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
