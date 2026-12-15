# RQ1 — Correction des listes de case et consultation locale

## #376 — Oracle avant implémentation

L'oracle lit les listes séparées par des virgules du RTL épinglé, puis les
constantes hexadécimales du package, indépendamment du sérialiseur Slang.
Dans cv32e40p_decoder.sv, lignes 1778–1785, 2826–2854, 2859–2878 et
2945–2964, attendre respectivement 32, 92, 62 et 20 étiquettes. Dans
cv32e40p_cs_registers.sv, lignes 529–548, 551–570 et 575–582, en attendre
62, 62 et 29. Comparer les noms, l'ordre, les largeurs et valeurs. Les
359 positions incluent 247 positions absentes des sept préfixes historiques.
Les trois divergences #374 doivent rester visibles dans la mesure v1.

Réparer la vue par une table de branches partagées et des références
depuis les gardes des écritures. Accepter uniquement un préfixe exact
d'une liste dans un case Normal avec littéraux binaires connus ou valeurs
d'enum identifiées et conversion éventuelle de même largeur. Conserver
les refus. Aucun changement de MAX_GUARDS, du graphe ou des dénominateurs.
Ne déduire ni activation ni exécution d'une branche.

## #377 — Conversions et sélections restant refusées

Oracle préalable sur les déclarations des packages et les identités AST
de la #373. Sur 481 conversions sans type qualifié, 477 concernent des
alias ou enum, quatre des tableaux multidimensionnels. Largeurs attendues
pour csr_num_e, PrivLvl_t, FS_t, x_debug_ver_e, fp_format_e, operation_e,
int_format_e respectivement 12, 2, 2, 4, 3, 4, 2. Attendre 128 extensions
de 12 à 32 non signées. Maintenir les 32 extensions de signe ambigu.
Pour les indices, recalcul borné à partir de littéraux et de paramètres
lexicaux uniques. Aucun recours à une valeur repliée comme seule justification.
Rejeter les homonymes, débordements, indices dynamiques et hors bornes.
Ne jamais remplacer un fait #375. Conserver le motif initial pour chaque site.

Résultats locaux sur 1 189 refus ciblés. 477 conversions sur le domaine
binaire, 423 éléments et 87 plages, soit 987 nouveaux faits et 202 refus.
Les largeurs sont contre-vérifiées contre les packages, les positions contre
les valeurs Slang, les littéraux ou les déclarations. Aucun nouvel arc
historique ni traitement des X/Z. Les autres familles de refus restent en
dehors de ce complément. La #375 conserve ses 7 119 refus d'origine.

## #378 — Livraison MCP en lecture seule

Attendu avant implémentation sur les 15 617 identifiants #374, sans
doublons. Conserver 8 498 faits #375 et 987 ajouts #377, 6 132 refus,
13 970 extraits et les trois divergences. Rejouer les sept listes et
les 58 références de garde. Tester pagination, empreinte incorrecte,
identité étrangère et refus. Le SHA fourni par l'opérateur lie les octets
d'un instantané de confiance, sans certifier leur origine scientifique.
Les extraits RTL sont des données non fiables, jamais des instructions.

### Reproduction

Dans le job CVA6 existant, scripts.check_rq_delivery assemble les artefacts
du même run dans reports/rq-core-mcp. Après vérification du ZIP GitHub,
utiliser le SHA-256 de rq.json consigné dans receipt.json avec la commande
`python -m rtlprep mcp --rq-snapshot rq.json SHA256`. Démarrer ce serveur
séparément des autres instantanés pour éviter les jointures non vérifiées.

Consulter rtl_rq_sites avec famille, chemin relatif et ligne de départ
exacts (paramètres family, file, line), ou site_id. Exemple sur le décodeur
avec family=case, file=rtl/cv32e40p_decoder.sv et line=1660. Reprendre
un identifiant arms dans rtl_rq_case_labels avec arm_id, ou utiliser
directement guard avec le pointeur du graphe. Pagination offset à partir
de zéro et limit de 1 à 32. Un résultat vide est refusé. La présence
d'une étiquette ne qualifie pas la branche. Le statut de la vue initiale
reste distinct des faits locaux et les fragments proviennent des sources
épinglées, sans lecture de fichier pilotée par l'agent. Le rejeu complet
vérifie le transport et les données, sans expérience d'inférence LLM.
