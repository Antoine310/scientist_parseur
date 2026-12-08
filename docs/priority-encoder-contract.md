# Contrat du codeur de priorité verilog-axis

Le codeur utilise le véritable `rtl/priority_encoder.v` à
`48ff7a7e2ef782cf778d47910cf85835c64b1bce`, blob
`cf82512ba84c43cfddc7728782493241b563b8f3`. Les largeurs 2, 3, 5 et 8
exercent des branches générées et le rembourrage d'une largeur irrégulière.
Les deux directions de priorité sont traitées dans chaque configuration.

L'oracle formel exprime la validité, la sélection d'un bit actif et la
relation d'ordre vis-à-vis de tous les bits actifs. Le second oracle
énumère les bits pour obtenir leur minimum ou maximum et vérifie le mot
one-hot. L'entrée nulle impose une validité nulle. L'index et le mot
one-hot sont alors enregistrés à titre d'observation hors contrat.

SBY/Bitwuzla donne `prove=PASS`. Inverser le sens dans l'oracle, avec le
même RTL, donne un contre-exemple `bits=17`, index RTL 0 et index attendu
par l'oracle perturbé 4. Le VCD est relu séparément. Icarus Verilog du même
OSS CAD Suite teste les **600 vecteurs**, dont 592 valides. Les huit
entrées nulles restent dans le rapport. La preuve concerne ces huit
élaborations combinatoires binaires. Les autres largeurs et les valeurs
d'état X/Z restent à étudier.

```sh
python -m scripts.run_priority_encoder_pr252 \
  --source-root upstream_unknown/verilog-axis --out /tmp/encoder-contract
```
