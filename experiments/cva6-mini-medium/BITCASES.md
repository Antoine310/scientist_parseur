# Vérification complémentaire de la position des champs

Les six modules supplémentaires ne présentent aucun des recouvrements de champs détectés sur le décodeur initial. Les questions D7 à D12 complètent donc le test des positions de bits sur le même décodeur. Elles ne constituent pas une validation sur une autre architecture. Les douze mots sont appliqués au RTL et non choisis d’après les réponses de l’API.

Depuis le répertoire du banc initial, après les étapes décrites dans le README et FACTORS.md

```sh
python bitcases.py
sh bitsim.sh
python -m pytest -q test_bits.py
```

Le test compare uniquement le document de base à ce même document avec les correspondances de champs, pour chacune des deux représentations. Les requêtes viennent après les comparaisons prioritaires si le budget restant le permet.
