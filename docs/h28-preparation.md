# H28 · Préparation des benchmarks et séparation des corpus

Départ [#579](https://github.com/Antoine310/scientist_parseur/pull/579)
9a66ba5. Protocole hors ligne uniquement. Préparer les expériences
pendant la fin des vérifications CI de H27. Aucun crédit attribué, aucune
inférence, aucun choix de modèle ou de tarif. Aucune fusion.

## Contrat antérieur aux nouveaux bancs

Trois volets à maintenir séparés.

1. **Diagnostic local public.** Reprendre les onze questions H20 avec
   leurs quatre entrées A, B, R et F vérifiées en [H27](h27-factorisation.md).
   Comparer des valeurs et les lignes d’écriture. Conserver les deux
   replis même si les messages R et F sont identiques. Les représentations
   peuvent donner directement une partie de la réponse.
2. **Chaînes publiques de processeur.** Ajouter deux familles, trois
   questions chacune, dont une entrée partiellement inconnue par famille.
   CV32E40P, du LSU à l’interface OBI. CVA6, des octets de la SRAM
   alignée aux deux mémoires derrière leurs enveloppes. A contient les
   fichiers complets numérotés et B les blocs et raccordements requis.
   P et Q reprennent le même cadrage que B, en remplaçant seulement les
   blocs combinatoires annoncés par les messages de H27b et H27c. Seul
   le contraste P/Q isole cette transformation. Maintenir les mêmes
   données et hypothèses par question. Conserver les statuts de refus.
   Établir les attentes par lecture manuelle avant simulation des modules
   originaux et vérifier les deux complétions des entrées inconnues.
3. **Réserve indépendante du lot 7.** Contrôler exclusivement les
   engagements publics. La réserve et ses corrigés restent scellés. Ne
   pas extrapoler les formats H27 à ses tâches ni réutiliser les deux
   cœurs de développement comme réserve. Aucune évaluation confirmatoire
   tant que les conditions de passage du [lot 7](lot7-reserve.md)
   et du lot 6 ne sont pas satisfaites.

## Conditions communes

Geler les prompts et leur ordre avant les appels. Pour chaque famille,
quatre bras, deux passages en ordre inverse, rotation du premier bras
par question. Un modèle à la fois, nouvelle session sans historique ni
outil pour chaque message. Aucune adaptation au résultat, aucune reprise
automatique. Garder les vues identiques comme contrôles de répétition,
sans les compter comme nouveaux cas indépendants. Distinguer une répétition
du même prompt d’une deuxième expérience indépendante.

Consigner exactitude, provenance, abstention justifiée, erreurs et coût
complet. Les explications, affirmations causales et citations supplémentaires
doivent recevoir une revue indépendante. Une réponse de référence relue
par son propre barème reste au stade de revue. Un verdict de réussite
scientifique ne peut pas découler de la préparation. Prévoir des contrôles
négatifs sur troncature, citation, contenu, confusion de front et certitude
injustifiée. Ne jamais exécuter le texte d’un candidat.

## Vérification des chaînes avant génération des messages

Attentes et barème dans `44b8262`. Sept instances vérifiées par chemin,
définition et paramètres après réélaboration des deux configurations.
Les bancs exécutent les modules originaux, octets vérifiés, isolés de
leurs parents. Les commandes sont injectées aux bornes des chaînes.
Elles ne démontrent ni l’accessibilité d’un état par programme, ni la
correction du CPU. Les inconnues désignent deux cas binaires possibles,
sans simulation à quatre états.

- **CV32E40P.** LSU et interface OBI, paramètres PULP_OBI à zéro,
  profondeur deux, TRANS_STABLE à un. Les quatre couples désalignement
  et acquittement donnent avant le front des masques `e, e, 1, 1`, une
  donnée `22334411`, des adresses `1001, 1001, 1000, 1000`, une requête
  constante et un incrément `0, 1, 0, 1`. Le premier contrôle s’est arrêté
  sur CASEINCOMPLETE, ligne 332. Le décodeur séparé de
  `data_misaligned_o` pose une valeur par défaut ligne 329 et traite
  explicitement les types 00 et 01. Le banc fixe 00. Seul le diagnostic
  exact est attendu au rejeu. Aucun changement de RTL.
- **CVA6 RV64.** SRAM de données du cache d’instructions, deux tranches
  de 64 bits, deux enveloppes et deux mémoires. Modèle de simulation
  derrière la directive de synthèse de l’enveloppe. Les quatre masques
  `0000, 0001, 0100, 0101` conservent l’octet huit à `88` après C2 et
  C3. C4 donne respectivement `88, 88, ff, ff` pour cet octet et
  `00, ab, 00, ab` pour l’octet zéro. Les trois diagnostics de H26
  restent exigés à l’identique. Aucune lecture initiale indéfinie notée.

Huit observations Verilator 5.040 concordantes, dont trois témoins
supplémentaires. Les deux questions à entrée inconnue utilisent des
trajectoires déjà comptées. Dix tests de références et de traces réussis.
Une observation de ces points ne fournit aucune preuve universelle.

## Grille publique gelée

Le [préparateur](../scripts/h28_prepare.py) lit les messages et reçus
H27 vérifiés par empreinte. Les questions H20 et les corps des vues
sont conservés avec une nouvelle consigne commune de réponse et d’ordre.
Le coût inclut cette consigne. Les deux questions `wild` conservent le
même repli textuel dans R et F. Les faux doublons ne doivent pas devenir
des cas indépendants.

Pour les chaînes, le [sélecteur explicite](../scripts/h28_contexts.py)
conserve les raccordements et les lignes séquentielles. Les intervalles
sont inclusifs et constants entre variantes. La découverte des lignes
par un agent n’est pas évaluée. B est donc un témoin ciblé exigeant.

| Vue | Contenu remis au modèle | Comparaison |
|---|---|---|
| A | Fichier local entier ou deux ou trois fichiers de la chaîne, numérotés | Effet du volume et de la sélection |
| B | Bloc RTL local ou extraits numérotés avec leurs raccordements | Référence ciblée manuellement |
| R | Équations locales et lignes gagnantes, ou repli explicite | Synthèse déjà calculée |
| F | Même contenu que R, garde commune à la valeur et à la ligne | Effet de la factorisation R vers F |
| P | Extraits de B avec blocs remplacés par leurs écritures et gardes partagées | Effet du changement de format, avec métadonnées |
| Q | Même contenu que P avec listes de jetons compactées | Effet du codage P vers Q |

Dans L les blocs 119–166 et 172–180 sont remplacés. Dans S le bloc
53–63 et dans M le bloc 115–123 le sont aussi. M est présent deux
fois dans P et Q car il existe deux instances. B en présente la source
commune une fois. Le refus de bras imbriqué dans L et celui de cible
dans S restent explicites. Le [contrôle](../scripts/h28_audit.py)
rapproche les lignes de A et B des fichiers, vérifie les raccordements
inchangés, la présence des citations, les substitutions et les coûts.
Le lecteur indépendant retrouve P et le message direct de H27b.
R et F peuvent contenir une réponse déjà calculée. L’interprétation du
contraste B contre P ou Q doit également tenir compte des métadonnées.

### Entrée par passage

Comptage hors ligne cl100k_base, sans enrobage fournisseur, cache ni
sortie. Une ligne regroupe uniquement ses propres questions. Le signe
est celui du coût du dernier format par rapport à B.

| Groupe public | Questions | A | B | R ou P | F ou Q | Écart |
|---|---:|---:|---:|---:|---:|---:|
| Circuits locaux, R et F | 8 | 2 463 | 2 231 | 2 350 | 2 340 | +4,89 % |
| Extraits CVA6, R et F | 3 | 40 738 | 882 | 954 | 852 | −3,40 % |
| LSU et OBI, P et Q | 3 | 32 165 | 12 854 | 15 476 | 15 008 | +16,76 % |
| SRAM CVA6, P et Q | 3 | 21 183 | 12 936 | 16 596 | 16 092 | +24,40 % |

La vue Q économise respectivement 468 et 504 tokens face à P. Face
à B, elle en demande 2 154 et 3 156 supplémentaires. En moyenne par
question, il faudrait récupérer 718 et 1 052 tokens de sortie pour
équilibrer le nombre total de tokens si les entrées facturées avaient
cette taille. Le point d’équilibre financier dépend des tarifs, du
cache et du coût de construction. La qualité des réponses reste à mesurer.
Sur les cas locaux CVA6, F économise 21 et 15 tokens mais coûte six
tokens de plus sur FLU. Conserver les résultats par cas.

### Plan opératoire, sans lancement

- 17 questions, quatre formats par question. 68 cellules, 66 messages
  distincts. Deux passages, rotation des bras et ordre inverse à
  l’intérieur de chaque question au deuxième passage. Les trois
  questions d’une chaîne partagent des prémisses. Ne pas analyser les
  136 emplacements par modèle comme autant de problèmes indépendants.
- Prévision de **390 240 tokens d’entrée** pour deux passages complets
  par modèle, dont 105 620 pour le local et 284 620 pour les chaînes.
  Aucun chiffre de sortie ou de coût réel d’inférence. Par passage,
  cinq entrées A dépassent 8 192 tokens. Le maximum de 28 255 est
  inférieur à 32 768 avant enveloppe et sortie. Vérifier la capacité
  avec le tokenizer du modèle, sans tronquer ni éliminer un bras.
- L’[outil hors ligne](../scripts/h28_accounting.py) sépare identifiant
  d’essai et empreinte de message. Le plan antérieur `rq3_api.plan`
  refuse les corps identiques. Il reste inchangé. Ne pas le réutiliser
  directement, ni modifier les messages pour contourner ce refus.
  Pour une future exécution, figer le modèle, le tarif daté, les plafonds,
  l’isolation, les sélections et l’autorisation. Réserver pour chaque
  essai le plafond d’entrée au prix plein plus le plafond de sortie.
  Le calcul de capacité ne vaut jamais autorisation.
- Le lecteur de reçus Responses vérifie l’ordre, les identifiants de
  réponse, le modèle et les totaux déclarés. Le collecteur futur devra
  authentifier le lien entre requête et réponse avec un journal durable
  et refuser les relances ambiguës. Aucune connexion dans ce lot.
  Journaliser séparément entrées, cache, sorties, raisonnement, total,
  coût et latence. Les sous-totaux cache et raisonnement sont déjà
  inclus. Les totaux observés sur un préfixe excluent les essais manquants.
  Un refus du service ou un dépassement de budget reste distinct d’une
  abstention scientifique justifiée.
- Présenter à un candidat isolé uniquement le contenu du message
  sélectionné. Les noms de fichiers sont des SHA-256. Le manifeste,
  le code, la grille, les corrigés et les reçus restent côté opérateur.
  Aucun mélange entre sessions. Les [attentes](../scripts/h28_oracle.py)
  utilisent des listes ordonnées. Les lignes intermodules sont un
  ensemble minimal. Toute citation supplémentaire, justification,
  abstention ou assertion causale doit être relue. Conserver aussi
  les erreurs de forme et les preuves insuffisantes.
- La réserve du lot 7 garde ses 72 questions, dont 24 à abstention,
  12 familles et 24 configurations. Seuls ses engagements publics ont
  été vérifiés. Les trois classes de modèles et les seuils du lot 6
  restent applicables à cette future comparaison indépendante. Aucune
  validation du gain ni décision de routage O9 sur le pilote public.

### Reproduire et reprendre

Suivre la [reproduction de H27](h27-factorisation.md). Conserver le
répertoire de A dans PAIRES, les résultats de B dans PARTAGE avec
`C.json`, `R.json`, `C.catalogue` et `R.catalogue`, puis les deux
relevés de C dans LEXICAL avec `C.json` et `R.json`. C désigne le
CV32E40P et R le CVA6 RV64. Les répertoires des sources officielles et
les 27 entrées de référence restent ceux du même rejeu. Outillage natif
identique à H27, tiktoken 0.12.0, rangs vérifiés et Verilator 5.040.

```sh
python -m scripts.h28_prepare RAPPORTS CV32 CVA6 ARCHIVE_CL100K PAIRES PARTAGE LEXICAL SORTIE_NEUVE
python -m scripts.h28_audit SORTIE_NEUVE ARCHIVE_CL100K
python -m pytest -q tests/test_h{20,25,26,27,28}* tests/test_lot7*
```

Deux constructions ont retrouvé les mêmes octets du manifeste. SHA-256
`d6fb29962e62269a5424e82fa47a1886f470d0a06e648080d2c28fa31643e118`.
Le contrôle final relit les 66 fichiers et teste les 17 clés et leurs
mutations. Les contrôles ciblés totalisent 234 tests réussis, dont
17 propres à H28. Suite locale avec les sources épinglées, 5 379 réussites.
Le fichier `times.json` reste distinct du manifeste. Sur le second passage,
la liaison aux deux configurations a pris 5,55 s au total, les deux bancs
15,69 s avec compilation, la préparation des vues des chaînes avec leurs
contrôles 1,97 s et la relecture finale 0,11 s. Ce sont des mesures locales
ponctuelles. Ajouter les coûts amont de H27 en cas de reconstruction.

Les validations GitHub et le SHA final de la PR se consultent sur
[#580](https://github.com/Antoine310/scientist_parseur/pull/580).
Le certificat doit confirmer la CI, les archives et le rejeu hors ligne
sur cette révision. Aucune fusion ou campagne d’inférence engagée ici.
