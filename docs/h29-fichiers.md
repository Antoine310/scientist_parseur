# H29 · Comparer à fichiers entiers

Départ [#582 certifiée](https://github.com/Antoine310/scientist_parseur/pull/582#issuecomment-7885644801)
à `211f071ee13b5eba2bc85f6247aadb14d4b156a5`, CI 50616388567.
La campagne H28a est close. Aucune réutilisation de son autorisation.

## Statut après la préparation

La [revue du protocole](roadmap-objectifs-8-9.md) classe **I** comme
**RTLPrep-Fichiers-Index**, témoin hybride. Son nom initial est conservé
ci-dessous pour la traçabilité. Le [générateur](../rtlprep/file_context.py)
livre tout le texte numéroté de N, une légende et un index de positions
d’écriture et de branches. L’index seul omet les expressions affectées
et les prédicats. Le RTL inclus permet au modèle de les retrouver.

Le [plan figé](../benchmarks/h29/plan.json) prévoit A/I. À numérotation
identique, I ajoute 13 192 tokens à N sur deux passages (**+7,61 %**,
hausse sur 17 questions sur 17). N est hors grille. Un futur essai sur
l’apport propre de l’index devrait comparer N et I dans un autre protocole.
La vérification du RTL restitué valide la conservation du texte dans ces
cas. L’utilité pour le raisonnement et la fidélité d’une représentation
autonome restent à mesurer.

**Les 68 générations restent en attente.** Le plan, les questions et les
empreintes d’origine sont inchangés. La prochaine étape est le contrôle
hors ligne de la représentation autonome à fichiers entiers.

## Protocole avant mesure

Reprendre les 17 questions publiques H28a, leurs consignes, stimuli, clés et
fichiers sans correction rétrospective. Deux passages, inverser l’ordre dans
chaque paire au second et alterner le premier format par question. Zéro
historique ni outil, même modèle et même budget de sortie dans chaque paire
si un lancement ultérieur est autorisé. Geler les deux contextes avant
génération. La réserve de 72 questions reste fermée. Les prix de H28a
servent uniquement au devis. Les comptages locaux ne sont pas une facture.

- **A, RTL-Fichiers.** Reproduire les 17 messages A à l’octet près.
- **I, RTLPrep-Fichiers.** Transformer chaque fichier sans consulter les
  questions ni les réponses. Numéro décimal par ligne, identité de fichier
  en tête pour les chaînes. Conserver le texte physique, commentaires,
  blancs, processus secondaires, macros et code hors configuration compris.
  Intégrer un index compact des écritures et chemins de contrôle de tous
  les `always_comb` physiques via le moteur H23. Vérifier la correspondance
  avec les reçus H27 par instance. Les autres constructions restent
  consultables dans le texte. Les refus sémantiques restent refusés.
  Cette vue hybride est nouvelle. F et Q de H28a étaient des vues de blocs.
- **N, témoin de numérotation hors ligne.** Même présentation des fichiers
  que I sans index. Décomposer exactement les écarts de tokens d’entrée
  par message complet, légendes incluses. Sans essai N auprès du modèle,
  un écart de qualité entre A et I ne peut être attribué au seul index.

Périmètre primaire, huit circuits publics puis trois fichiers locaux CVA6,
trois questions LSU–OBI et trois SRAM. Ne pas agréger les répétitions comme
des problèmes indépendants. Distinguer le texte physique des occurrences
élaborées, les chemins syntaxiques de la priorité effective et les chaînes
isolées de l’exécution du CPU. Le coût de trouver les fichiers reste hors
mesure. La sélection des blocs B de H28a reste un témoin secondaire.

## Conditions bloquantes

Vérifier toutes les sources, les relations par une seconde lecture et les
coordonnées en remontant des écritures. Restaurer les fichiers depuis le
message sans accès implicite. Vérifier l’égalité des contextes pour les
questions partageant les mêmes fichiers. Refuser toute altération de
ligne, de garde, d’ordre, de format, de grille ou de budget. Ne supprimer
aucun cas pour rentrer dans une fenêtre. Distinguer les blocs physiques
sans correspondance H27, sans les déduire inactifs dans toute configuration.

Tout nouvel essai facturé nécessite un plafond propre et le comptage des
entrées. Conserver valeurs, lignes, justification relue séparément, cas
indéterminés, désaccords, refus, erreurs, troncatures, entrées, sorties
dont raisonnement, coût total et latence. Conserver les résultats négatifs
et distinguer les dépenses de construction et d’inférence. Aucun gain
présumé. Les questions connues et les témoins au plafond de H28a limitent
la portée de ce diagnostic.

## Référence avant construction de I

[Contrôle indépendant](../scripts/h29_reference.py) après 83a6813. Les 17
messages A sont identiques aux références de H28. Les 16 sources distinctes
comprennent huit circuits, trois fichiers locaux et cinq fichiers des
chaînes. Référence physique par remontée depuis les affectations avec
slang 12.1.0, à partir des intervalles du catalogue H27, des circuits et
d’un bloc complémentaire de ex_stage.sv aux lignes 332–338. Ce bloc sous
`CVA6Cfg.SuperscalarEn` ne possède pas de correspondant dans le catalogue
élaboré considéré. L'index de I devra le retrouver sans ces intervalles.

La première remontée limitée aux affectations simples a manqué les deux
`&=` aux lignes 1465 et 1466 de cva6.sv. L’écart a été détecté par H27.
La référence corrigée inclut les expressions d’affectation composées.
Au total 42 blocs et 179 écritures physiques attendus, dont 16 blocs
et 30 écritures sur les petits circuits. Pour les deux CPU, 25 des 26
blocs correspondent à 77 occurrences et 387 écritures après élaboration.
Les 30 refus H26 de cet échantillon sont conservés. Comparer les cibles,
opérateurs, expressions, coordonnées, ancêtres, clauses et étiquettes.
Le frontal est partagé, les parcours sont distincts. Empreinte de la
référence `b6c10c68498cc614b06b2481f05aa0cc13fa8991bdffd8ba9ec6da5edf719057`.

## Mesure de livraison

Le [constructeur](../rtlprep/file_context.py) ignore la question et les
solutions. Le lexer localise les blocs physiques `always_comb begin … end`.
La descente H23 traite chaque bloc dans une enveloppe syntaxique isolée.
Le [lecteur](../scripts/h29_reader.py) reconstitue les fichiers depuis le
message sans accès au dépôt. L’index regroupe les écritures par bloc et
cible. Un renvoi indique l’opérateur et sa position puis les contrôles
englobants dans leur ordre lexical. Par exemple dans multiplier.sv,

```text
@95 sign_b | =97.12 =102.14/100.5T =109.14/100.5F/104.14F
```

Le bloc commence ligne 95. L’écriture de la ligne 97 est inconditionnelle
dans ce bloc. Celle de la ligne 102 se situe dans la branche positive
de la ligne 100 et celle de la ligne 109 dans les deux branches négatives
imbriquées. Le contenu exact des expressions reste dans les lignes
remises. Le code comporte aussi les processus séquentiels, les ports et
les raccordements. L’index ne calcule pas leurs relations temporelles.
C’est une projection des chemins physiques à partir du même moteur que
H27, sans injection de données d’autres fichiers ni d’états calculés.

Les 4 220 lignes et 168 353 octets des 16 sources sont restitués à
l’identique. Les 179 écritures et chemins concordent avec la référence
71bfd22. Les cas wild0 et wild1 ont fait échouer la première comparaison
stricte des jetons. Pour `2'b1?`, le lexer sépare le caractère `?`
du chiffre alors que le parseur les joint. Maintenir les deux divergences
de frontière à l’octet 165, avec contrôle des intervalles d’octets H21.
Toute divergence supplémentaire bloque la campagne. L’index de ce
sous-ensemble ignore la faisabilité et les variantes de configuration.
Aucune validation d’un lecteur général de SystemVerilog.

### Tokens locaux sur deux passages

| Famille | A | N, hors génération | I | I face à A |
|---|---:|---:|---:|---:|
| Petits circuits | 4 926 | 4 898 | 6 618 | +34,35 % |
| CVA6 local | 81 476 | 75 666 | 77 820 | −4,49 % |
| LSU et OBI | 64 330 | 55 342 | 63 100 | −1,91 % |
| SRAM CVA6 | 42 366 | 37 332 | 38 892 | −8,20 % |
| Ensemble | 193 098 | 173 238 | 186 430 | −3,45 % |

Mesures cl100k_base sur les textes intégraux. I est plus court que A
pour 8 questions sur 17. Le coût d’entrée diminue de 19 860 tokens
avec le changement de numérotation puis augmente de 13 192 tokens
avec l’index. Sur le multiplicateur, A, N et I demandent respectivement
2 256, 2 098 et 2 344 tokens par passage. Les 2 216 entrées A reçues
du fournisseur sur ce cas H28a illustrent la différence des compteurs.
Aucune inférence de gain de raisonnement ou d’économie sur la facture.

[Plan figé](../benchmarks/h29/plan.json), empreinte
`d7a799fd66037e9f19d699bc78cff75f14a78939e294886ca61a8ee2dd820d5f`.
13 contextes par format, 51 messages uniques en incluant N, 68 positions
A/I. Au tarif H28a de 1 et 5 USD par million de tokens, 379 528 entrées
locales et deux fois les 10 912 sorties A historiques donnent 0,488648 USD
pour Terra Medium. Avec toutes les sorties à 2 048 tokens, 1,075848 USD
sur les mêmes entrées estimées. Hors taxes, change, construction et
vérification locale. Le plafond éventuel doit être vérifié sur les entrées
du fournisseur avant la première génération.

### Sensibilité aux numéros et simulation des textes restitués

Mesure supplémentaire décidée après le bilan local. Sur deux passages, en
gardant les questions et les noms de fichier de A mais en supprimant ses
préfixes de ligne, 4 518, 67 426, 49 990 et 34 572 entrées dans le même
ordre. Ce total de 156 506 donne un surcoût de 19,12 % pour I. La consigne
demande toujours de citer les lignes. Cette mesure change l’accès aux
coordonnées et reste hors grille. Elle ne modifie aucun texte prévu.

[Vérification dynamique](../scripts/h29_simulate.py) sur les octets décodés
de I, authentifiés avant compilation. Icarus 14.0, révision 0b15315c1,
retrouve les sorties y de H20 et les huit pilotes monitor pour les 2 048
entrées binaires. L’oracle supplémentaire calcule monitor à partir de la
parité des quatre bits de d et de la conjonction de a et b. Les observations
et diagnostics de Verilator 5.040 concordent avec H28 pour les quatre couples
de désalignement et d’acquittement du LSU et les quatre masques SRAM.
Conserver le CASEINCOMPLETE du LSU et les trois avertissements SRAM.
Ces exécutions portent sur le RTL restitué, pas sur une interprétation
exécutable de l’index. Pas de nouvelle preuve SAT ni d’exécution du CPU
entier. Empreinte de sim.json
`c1b96bf0a91432d75939e0aebd2f639b24dc55b3c4632a03aa40753e35f11f34`.

### Reproduire sans envoi

Utiliser les sources épinglées de H28, l’archive de rangs de H27,
le répertoire de catalogues de #578 et celui de #580. Le lecteur de
plan fonctionne aussi sans ces sources ni les outils EDA. Les fichiers
de messages ne doivent pas être versionnés. Le plan ne contient ni
corrigé ni texte RTL. Seul A puis I ou I puis A suivant la rotation font
partie de la grille. Vérifier le manifeste avant toute autre utilisation.

```sh
python -m scripts.h29_plan
python -m scripts.h29_prepare CV32 CVA6 ARCHIVE_CL100K PARTAGE H28 H29
cmp benchmarks/h29/plan.json H29/manifest.json
python -m scripts.h29_simulate H28 H29 H29/sim.json
python -m pytest -q tests/test_h29*
```

Les temps de construction et de lecture sont séparés dans times.json
et exclus des empreintes. L’estimation de consommation ne remplace ni
une vérification du tarif au lancement ni un budget supplémentaire.
Conserver le plafond antérieur clos et la réserve intégralement scellée.

## État de validation hors ligne

Le test négatif ajouté pour monitor a d’abord échoué en appelant la clé
H20 avec le nom du cas au lieu de sa famille (535 réussites et un échec).
Correction du seul appel de test, sans changer l’oracle. Puis 536 tests
ciblés réussis et 5 451 réussites sur la suite locale complète avec
les deux corpus. Les trois préparations successives donnent les mêmes
messages et le même plan. Aucun appel de modèle, aucun débit nouveau.
[CI et vérification des archives de la PR](https://github.com/Antoine310/scientist_parseur/pull/583).
