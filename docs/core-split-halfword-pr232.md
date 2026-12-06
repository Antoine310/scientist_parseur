# Demi-mots et extension de signe à travers une frontière de mot

Le banc #231 exécute SH, LH et LHU aux quatre offsets, pour `0x80e5` et `0x4fe5`, avec les deux profils de bus. L'oracle de mémoire calcule les voies pour les deux octets avant de dériver la valeur signée et la valeur non signée. Les signatures supplémentaires lisent les deux mots voisins et vérifient que les octets hors voies conservent leur sentinelle `0xff`.

Aux offsets 0, 1 et 2, le demi-mot tient dans un seul mot OBI, avec les masques `3`, `6` et `c`. En particulier, une adresse impaire à l'offset 1 ne demande pas de deuxième battement. À l'offset 3, le LSU présente les masques `8` et `1` sous un seul PC EX et une seule admission ID. Avec `0x80e5`, LH donne `0xffff80e5` et LHU donne `0x000080e5`. Pour `0x4fe5`, les deux résultats valent `0x00004fe5`. La logique de réassemblage et le choix d'extension sont vérifiés dans la source LSU épinglée, lignes 231–258, sous blob `f9c4db4a85974ae6801b8525b194458e6f9fccad`.

Les seize trajectoires donnent 188 transactions, 870 échantillons EX et 60 battements pour 48 instructions SH/LH/LHU. Les campagnes héritées LW/SW sont rejouées sur le même binaire. Les réponses ont un cycle de latence dans ce banc. Les preuves combinatoires générales des masques, la variation des délais sur un accès fractionné et les erreurs restent ouvertes.
