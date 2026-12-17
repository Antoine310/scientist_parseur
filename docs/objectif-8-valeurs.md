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

## C1 — Valeurs effectives du frontal

InstanceParameters lit les paramètres de valeur non locaux déclarés
directement comme ports du corps élaboré. La liaison d'une référence
NamedValue requiert le chemin, l'adresse sémantique locale à cet AST,
le nom, le type et la constante concordante. L'adresse n'est jamais
exportée. Consommer le résolveur uniquement sur l'AST qui l'a créé.
Le rapport instance_parameters_v1 distingue bits, refus de forme ou
valeur, localisation manquante et désaccord avec l'initialiseur.

Entiers explicites de 1 à 64 bits, constantes dimensionnées avec signe
cohérent. Une constante élaborée contenant X/Z reste inconnue. Une
conversion antérieure vers deux états peut déjà avoir perdu ces bits.
La valeur est celle fournie par Slang, sans réévaluation de l'initialiseur
ou déduction générale de sa cause. Garder les deux ancrages distincts.
Le périmètre exclut types paramètres, localparam et imports.

`python -m scripts.check_o8_parameters` avec Slang 12.1 vérifie trois
profils et neuf observations cumulées (3, 4, 2), dont les deux valeurs
de EXTRA. Le recouvrement des profils interdit d'y voir neuf sites
physiques indépendants. Les cas signés et surchargés concordent avec
l'oracle. Le graphe historique reste inchangé.

## C2 — Reconstruire une expression locale sur les chemins NBA

`rtlprep.parameter_flow.parameter_flow(ast, expected_top=...)` produit
parameter_flow_v1. La vue est construite au passage de l'affectation dans
le parcours historique. Aucune jointure par ligne ou ordinal. La vue
historique de build_register_flow reste distincte et conserve ses inconnues.

Le contrat accepte un signal entier et un paramètre direct, dans les deux
ordres, pour XOR, AND et OR bit à bit. Les deux opérandes après conversion,
le résultat et la cible doivent être de même type explicite. Seule une
conversion du paramètre à largeur constante et bits vérifiés est admise.
La présence de la conversion, les types, les bits, les coordonnées et le
refus historique restent accessibles. Ni extension, ni troncature, ni
calcul avec X/Z. Qualification de l'expression si l'écriture est atteinte,
sans évaluation du signal dynamique. Les autres formes gardent leurs limites.

`python -m scripts.check_o8_decisions` vérifie les neuf couples cible et
ligne sur les trois profils, les 18 chemins locaux, les deux expressions
de chaque lane et les priorités, sous hypothèse binaire. Les écritures
répétées sur des branches ne sont pas de nouveaux sites. En restaurant
les refus historiques on retrouve tous les items register_flow v1.
Les mutations d'identité, de type, de constante, d'opération et de
temporisation contrôlent la portée des refus. Aucune preuve de faisabilité.

## C3 — Résumé texte par cible exacte

```sh
python -m rtlprep deps benchmarks/o8c/design.json --out reports/lanes
python -m rtlprep.behavior_summary reports/lanes/elaborated_ast.json --top lanes --target lanes.a.q
```

Entrée locale de confiance produite par Slang. La commande ne relance
aucun outil EDA. L'API summarize prend directement la vue C2 et le
chemin exact. Le résultat local_nba_summary_v1 porte son empreinte et
la portée du raisonnement. La notation anglaise donne le front, les
écritures numérotées localement, les types, les bits effectifs, les
références de déclaration et d'initialisation, les gardes et l'ordre.
Exemple de la branche avec deux écritures dans lanes.a.

```text
If lanes.a.en && lanes.a.clear => W1 then W2 | last W2
```

Les gardes utilisent la vérité binaire de signaux simples. Le dernier
identifiant désigne la dernière NBA programmée sur ce chemin seulement.
Une alternative sans écriture locale est explicite. Inventaire partiel,
identité insuffisante, cible absente de la vue, plusieurs writers, forme
non prise en charge ou résumé dépassant 64 Kio entraînent un statut
distinct sans texte partiel. La sélection conserve les lignes et la
colonne de l'affectation mais omet notamment les colonnes des paramètres
et les diagnostics historiques détaillés. Consulter C2 pour les détails.
Aucune réversibilité intégrale, parité MCP ou utilité LLM revendiquée.

`python -m scripts.check_o8_summaries` livre sept résumés et trois
recherches négatives sur les trois profils. La fidélité de la notation
et son coût doivent être mesurés séparément.

## C4 — Protocole avant mesure

Relecture indépendante sur le panel figé de sept cibles et trois requêtes
absentes. Vérifier les fichiers, positions, types, masques, gardes, chemins
et priorités. Refuser les mutations. Comparer les bits calculés depuis le
texte et l'oracle manuel à Verilator 5.040 après stabilisation. Sur les
lanes, 2 × 4 × 16 = 128 observations. Sur store_bit, imposer les deux
valeurs de d et de en à chaque feuille active, soit (2 + 3) × 4 = 20.
Pour b, préparer mid au front de ca avant de stimuler cb. Consigner
séparément les cas sans écriture locale et l'état observé du banc.

Sur chaque cible positive, une question identique en anglais avec le
chemin déjà fourni, puis une des trois vues fixes. F fournit le fichier
RTL intégral numéroté du profil, J le JSON C2 de la cible avec la portée,
les limites et l'empreinte de vue, S tout le résumé C3 en JSON. Compter
les messages complets hors enveloppe avec cl100k_base, sans appel de
modèle. L'aide au ciblage de J et S est explicite. Ni égalité de tout
le contenu, ni coût total d'une consultation agentique ne sont supposés.

### Résultats sur le panel public

| Profil | Cibles | Chemins | Observations binaires | Dont sans écriture locale | F RTL | J JSON | S résumé |
|---|---:|---:|---:|---:|---:|---:|---:|
| EXTRA=0 | 2 | 4 | 8 | 2 | 548 | 1 738 | 504 |
| EXTRA=1 | 3 | 6 | 12 | 3 | 823 | 2 617 | 764 |
| lanes | 2 | 8 | 128 | 32 | 456 | 4 382 | 706 |
| Total | 7 | 18 | 148 | 37 | 1 827 | 8 737 | 1 974 |

Les sept textes donnent les mêmes lectures locales que l'oracle des
sources. Les trois cibles absentes restent not_in_view. Le lecteur
[distinct du producteur](../scripts/audit_o8_summaries.py) reconstitue
les alternatives et évalue les bits. Le [banc](../scripts/o8_simulation.py)
observe avant et après le front. Les 111 cas avec écriture concordent avec
la dernière opération attendue. Les 37 autres observent une valeur inchangée
dans ces bancs à writer unique. Cette observation ne permet pas de déduire
un maintien sur un autre circuit. Aucun espace d'états antérieurs exhaustif,
test X/Z, couverture CPU ou preuve formelle. Les profils se recouvrent.

Sur ces sept questions, S coûte 77,4 % de moins que J mais 8,0 % de plus
que F en tokens d'entrée. Le surcoût de 250 tokens sur lanes dépasse
l'économie cumulée de 103 tokens sur les deux autres profils. Les bras
ont des granularités différentes. F donne tout le fichier, J et S partent
d'une cible déjà localisée. Les chiffres excluent la construction,
les sorties, le coût de localisation et les descriptions d'outils.
Aucune qualité de réponse LLM mesurée. Garder F et ajouter un témoin
RTL ciblé lors du transfert. Ne pas déclencher RQ4 sur ce seul pilote.

### Reproduction hors ligne

Depuis la racine, avec Slang 12.1, Verilator 5.040 et les dépendances
de tokenisation de la CI (tiktoken 0.12.0, TGZ de js-tiktoken 1.0.21).
L'archive rtlprep-rq-o8-values conserve les observations, les empreintes
et les coûts par cible dans audit.json avec les trois autres rapports.

```sh
mkdir -p reports/rq-o8-values
python -m scripts.check_o8_parameters > reports/rq-o8-values/parameters.json
python -m scripts.check_o8_decisions > reports/rq-o8-values/decisions.json
python -m scripts.check_o8_summaries > reports/rq-o8-values/summaries.json
python -m scripts.audit_o8_summaries reports/rq-o8-values "$TGZ" > reports/rq-o8-values/audit.json
```
