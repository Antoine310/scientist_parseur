# O8-C — Paramètres et décisions séquentielles locales

## Contrat et oracles préalables C1 à C4

[Écart O8-C-INV](objectif-8-audit.md). Conserver le rapport historique
register_flow v1 et ses refus. Proposer une vue supplémentaire à partir
du même AST. Ne jamais identifier un paramètre par son seul nom.
Aucune modification de RTL épinglé, aucune inférence.

1. C1, résolution locale par instance, symbole et type élaborés. Refuser
   X/Z, références étrangères, largeur ou signedness incohérente. Garder
   la provenance du paramètre et celle de sa valeur effective.
2. C2, réconcilier les écritures NBA entières avec les expressions binaires
   qualifiées, conserver les conversions et vérifier l'ordre de priorité
   par chemin. Ne jamais promouvoir un refus sur un autre chemin.
3. C3, rendre lisibles le front, les gardes, les alternatives et la dernière
   écriture locale avec les sources et les limites. Signaler les inconnues.
4. C4, relire indépendamment le texte, confronter les résultats binaires
   à la simulation et mesurer hors ligne le coût complet des représentations
   comparées. Inclure les pertes et les écarts défavorables.

### Attentes dérivées des sources avant implémentation

- [store_bit](../benchmarks/o8a/design.sv) sur les deux profils de la #451.
  Pour a.cell_i et b.cell_i, INV est un bit non signé valant 1, ligne 8.
  Pour optional_lane.spare, uniquement sous EXTRA=1, INV vaut 0 ligne 1.
  Au front montant de clk, en vrai écrit le complément binaire de d
  dans les deux premières instances, d dans la troisième, ligne 4.
  Sinon aucune écriture du processus.
- [lanes](../benchmarks/o8c/lanes.sv) sur front descendant. MASK est
  signé sur quatre bits, -2 (1110) dans a et +3 (0011) dans b.
  La valeur est respectivement issue des lignes 1 et 12. Les données
  sont non signées. Pour (en,clear) égal à 00, 01, 10, 11 attendre
  les lignes [], [5], [4], [4,5]. Quand clear vaut 1, la dernière
  écriture est le ET bit à bit, sinon en vrai donne le XOR.
  Énumérer les 16 données et les quatre combinaisons par instance.
  Une branche sans écriture locale ne démontre aucun maintien global.

Les deux circuits sont publics et réservés au développement. Ces essais
ne qualifient ni tous les paramètres SV ni l'exécution d'un processeur.
