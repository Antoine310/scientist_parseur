# Observation dirigée du récepteur wbuart32

Le banc utilise `rtl/rxuart.v` à
`f43a6b83c3a70fb2ac0696a45c5545b233fb860b`, blob
`1506e563944a2da1c1b01be6c1a953ad92fdff7d`. Il encode les octets à
partir du format 8N1, bit de poids faible en premier. Les deux profils
utilisent 16 et 31 cycles par bit, un reset au départ et un repos initial
haut. Icarus Verilog du OSS CAD Suite épinglé mesure les entrées et les
sorties aux ports. Les oracles vérifient les stimuli, les octets de trames
valides, l'erreur de stop, le break et la reprise.

| Cycles par bit | Échantillons | Octets des trames valides | Strobe après stop erroné | Strobe après relâchement du break |
| --- | ---: | --- | --- | --- |
| 16 | 2 232 | 96, 21, A7, 43 | 5A au cycle relatif 421 | 00 au cycle relatif 261 |
| 31 | 4 317 | 96, 21, A7, 43 | 5A au cycle relatif 811 | 00 au cycle relatif 501 |

Les octets sont en hexadécimal. Les cycles sont relatifs au début de la
fenêtre de stimulus correspondante. Le premier essai supposait l'absence
de strobe dans la fenêtre de relâchement. Le journal a réfuté cette
hypothèse. Les écritures tardives sont enregistrées avec leurs cycles,
séparément des écritures des quatre trames valides. Une erreur de trame
est observée avant ces écritures tardives. Les fenêtres de reprise donnent
ensuite bien les octets attendus. La simulation porte sur ces deux profils
dirigés. La conformité UART générale, la parité, les autres formats et
l'origine interne précise des écritures tardives restent à établir.

```sh
python -m scripts.run_rxuart_pr253 \
  --source-root upstream_unknown/wbuart32 --out /tmp/uart-contract
```
