# Contrat formel du registre AXI-Stream

Ce transfert hors processeur analyse `axis_register.v` de
[verilog-axis](https://github.com/alexforencich/verilog-axis/tree/48ff7a7e2ef782cf778d47910cf85835c64b1bce),
déjà épinglé par le verrou RTL. Le blob
`93fe0bee6ff1f50d1e2236f5babc283bada2f1a2` est utilisé dans une seule
configuration, `REG_TYPE=2`, données 16 bits, `tkeep` de deux bits,
`tlast` et champs `tid`, `tdest`, `tuser` à deux bits.

L'oracle est une file de deux éléments ordonnée par les seules transactions
observables aux ports. À un front montant sans reset, il retire l'élément
présent lorsque la sortie accepte et ajoute l'entrée lorsque l'entrée accepte.
La validation établit que `tvalid` suit l'occupation, que le paquet exposé
est l'élément en tête et que la capacité reste bornée à deux. La stabilité
sous contre-pression porte sur le mot et tous les champs activés.

Le premier front montant réinitialise le dispositif. Une entrée valide
bloquée conserve le paquet jusqu'à la transaction ou au reset. La sortie
peut rester bloquée arbitrairement. Le modèle formel est à deux états.
La preuve ne porte que sur la sûreté dans cette configuration. Le délai
physique, la livraison éventuelle et la conformité AXI de l'environnement
restent hors périmètre.

## Résultats Cloud

- SBY/ABC PDR établit la propriété sans borne de cycles. Le premier essai
  par k-induction SMTBMC a rendu `UNKNOWN` avec base réussie. Aucune
  hypothèse n'a été ajoutée pour passer à PDR.
- Trois témoins SBY/Bitwuzla couvrent le remplissage avec deux paquets
  distincts sous contre-pression, la vidange après remplissage et l'échange
  simultané à occupation un.
- Le contrôle négatif inverse un bit dans l'oracle, avec le même RTL. SBY
  trouve un contre-exemple sur la comparaison du paquet. Le rejeu Python
  reconstruit les quatre traces avec une file indépendante à partir des
  champs portuaires.

Le rapport, les configurations SBY, statuts, logs et VCD sont conservés dans
le job formel existant. Leur type est distinct du résultat de l'analyse
structurelle historique de ce bloc.

```sh
python -m scripts.run_axis_register_formal_pr247 \
  --source-root upstream_unknown/verilog-axis --out /tmp/axis-register-proof
```
