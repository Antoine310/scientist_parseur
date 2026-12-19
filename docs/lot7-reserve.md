# Lot 7 après H17 · Réserve d'applications

## Contrat préalable à la construction

Conserver le [protocole #551](lot6-protocole.md) et son empreinte.
Le [plan de validation](../benchmarks/lot7/plan.json) complète la
spécification des contrôles avant construction du RTL. Aucun accès payant
ni changement du moteur. GitHub public ne reçoit que les engagements
agrégés, le code générique, les tests fictifs et le bilan.

Construire hors Git douze lignées originales. Pour chacune des tâches
documentation, diagnostic et modification, deux familles CSR et deux
hors CSR. Une seule source de référence par famille, deux valeurs d'un
paramètre binaire et les mêmes stimuli dans chaque paire. Vérifier un
contraste effectif. Unité statistique familiale. Ne rien choisir en
fonction de la réponse du moteur. Exclure les familles publiques, les
anciens pilotes et les réserves 7E et H. Comparer les sources, les formes
normalisées et les tâches, puis examiner les recouvrements conceptuels.
Un écart de texte ne garantit pas l'indépendance.

- Documentation, niveaux 1 et 2. Contrôle monofichier et description
  multi-signal avec affectations, gardes, priorités et provenance.
- Diagnostic, niveaux 3 et 4. Localisation au-delà du port, plusieurs
  frontières hiérarchiques, renommages, homonymes et séquences de fronts.
- Modification, niveaux 5 et 6. Quatre petits processeurs programmables de
  recherche avec état, mémoire et compteur de programme. Deux demandes
  indépendantes par configuration, chacune sur une copie de la base.
  Vérifier la modification locale puis son intégration par exécution de
  programmes. La validation reste limitée aux architectures construites.
- Par configuration, une troisième question laisse un bit d'entrée inconnu.
  Exiger deux historiques légaux compatibles à observations distinctes et
  une justification. Toute absence de réponse reste un échec.

Écrire séparément le modèle exécutable de référence avant les sources.
Geler sources, programmes, oracles, témoins, références de modification
et barèmes avant confrontation. Conserver les échecs et expliquer chaque
révision. Comparer huit fronts utiles après reset sur 256 séquences
communes par famille et quatre sondes par configuration, dans deux
simulateurs. Sur les processeurs, le programme est lu à l'adresse du
compteur observé. Compter une séquence une fois, même si deux simulateurs
la rejouent. Pour chaque changement, exiger un effet voulu, une
non-régression et un refus effectif de l'opération non autorisée. Réfuter
le contrôle négatif qui omet la condition d'autorisation. Compléter par
une équivalence SAT bornée des observables avec la base, sur quatre
fronts après reset sans activation autorisée de l'extension. Interdire
toute promotion de ce contrôle en preuve générale de sécurité.

La comparaison de modèles est bloquée. Préparer uniquement les émissions
de développement du protocole à blanc, sans communiquer de corrigé à un
candidat. Une réponse de référence relue par son propre barème ne constitue
pas une évaluation indépendante. Ne jamais exécuter une modification
proposée par un candidat dans le lecteur de la réserve.

## Gel privé avant confrontation

[Plan 30becaf](https://github.com/Antoine310/scientist_parseur/commit/30becaf).
L'engagement des entrées est le SHA-256 de la concaténation du nonce privé
de 32 octets et des octets du manifeste interne des sources, oracles,
stimuli, questions, barèmes et programmes de reproduction.

`509358382f5497689c1d70cfb2b7bc983453110116b5985f0a5fe6bd9731e345`

Deux propositions successives de stimulus de modification ne distinguaient
pas la base et la version modifiée dans les deux configurations. Le contrôle
sur spécification seule les a rejetées avant l'écriture du RTL. Un stimulus
commun discriminant a été fixé, sans modifier la règle de transition.
Les tables logicielles ont été figées avant les sources. Ce premier
engagement précède les simulations et ne certifie aucun de leurs résultats.
